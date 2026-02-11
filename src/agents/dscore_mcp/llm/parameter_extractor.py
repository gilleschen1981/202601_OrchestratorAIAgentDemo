"""LLM-based parameter extractor for MCP tools."""
import json
import logging
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

import google.auth
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI

logger = logging.getLogger(__name__)


@dataclass
class ExtractionResult:
    """Result of parameter extraction."""

    success: bool
    parameters: Dict[str, Any]
    missing_required: List[str]
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "success": self.success,
            "parameters": self.parameters,
            "missing_required": self.missing_required,
            "error_message": self.error_message
        }


class ParameterExtractor:
    """LLM-based parameter extractor for MCP tools.

    Uses LLM to extract required parameters from user message and context
    based on the MCP tool schema.
    """

    SYSTEM_PROMPT = """You are a parameter extraction assistant. Your task is to extract parameters required for API calls from user messages and context.

Rules:
1. Carefully analyze user messages and context to extract all required parameters
2. If parameter values are clearly present in the message or context, extract them directly
3. If a parameter is required but cannot be found, mark it as missing
4. Do not guess or fabricate parameter values
5. Return results in JSON format

Response format:
```json
{
    "extracted_parameters": {
        "param_name": "param_value",
        ...
    },
    "missing_required": ["list of missing required parameter names"],
    "reasoning": "brief explanation of extraction logic"
}
```"""

    def __init__(
        self,
        model_name: str = "gemini-2.0-flash-exp",
        temperature: float = 0.0,
        project_id: Optional[str] = None,
    ):
        """
        Initialize the parameter extractor.

        Args:
            model_name: Gemini model to use
            temperature: Sampling temperature (0.0 for deterministic)
            project_id: GCP project ID (auto-detected if not provided)
        """
        self.model_name = model_name
        self.temperature = temperature

        # Get Google Cloud credentials
        self._credentials, detected_project = google.auth.default()
        self._project_id = project_id or detected_project

        logger.info(
            f"Initialized ParameterExtractor with model: {model_name}, "
            f"project: {self._project_id}"
        )

    def _get_chat_model(self) -> ChatGoogleGenerativeAI:
        """Get a configured LangChain chat model instance."""
        return ChatGoogleGenerativeAI(
            model=self.model_name,
            credentials=self._credentials,
            temperature=self.temperature,
            max_output_tokens=1024,
        )

    def _build_tool_schema_description(
        self,
        tool_name: str,
        tool_schema: Dict[str, Any]
    ) -> str:
        """Build a human-readable description of the tool schema.

        Args:
            tool_name: Name of the MCP tool
            tool_schema: Input schema of the tool

        Returns:
            Human-readable schema description
        """
        lines = [f"Tool name: {tool_name}", "Required parameters:"]

        properties = tool_schema.get("properties", {})
        required = tool_schema.get("required", [])

        for param_name, param_info in properties.items():
            is_required = param_name in required
            param_type = param_info.get("type", "any")
            description = param_info.get("description", "")

            # Handle nested objects
            if param_type == "object":
                nested_props = param_info.get("properties", {})
                nested_required = param_info.get("required", [])
                lines.append(f"  - {param_name} (object, {'required' if is_required else 'optional'}):")
                for nested_name, nested_info in nested_props.items():
                    nested_is_required = nested_name in nested_required
                    nested_type = nested_info.get("type", "any")
                    nested_desc = nested_info.get("description", "")
                    lines.append(
                        f"      - {nested_name}: {nested_type} "
                        f"({'required' if nested_is_required else 'optional'}) - {nested_desc}"
                    )
            else:
                lines.append(
                    f"  - {param_name}: {param_type} "
                    f"({'required' if is_required else 'optional'}) - {description}"
                )

        return "\n".join(lines)

    def _get_required_params(self, tool_schema: Dict[str, Any]) -> List[str]:
        """Get list of all required parameters from schema.

        Args:
            tool_schema: Tool input schema

        Returns:
            List of required parameter paths (e.g., ["pathParameters.id"])
        """
        required = []
        top_required = tool_schema.get("required", [])
        properties = tool_schema.get("properties", {})

        for param_name in top_required:
            param_info = properties.get(param_name, {})
            if param_info.get("type") == "object":
                nested_required = param_info.get("required", [])
                for nested_name in nested_required:
                    required.append(f"{param_name}.{nested_name}")
            else:
                required.append(param_name)

        return required

    async def extract_parameters(
        self,
        intent: str,
        tool_name: str,
        tool_schema: Dict[str, Any],
        user_message: str,
        context: Optional[Dict[str, Any]] = None,
        existing_params: Optional[Dict[str, Any]] = None,
    ) -> ExtractionResult:
        """
        Extract parameters for an MCP tool using LLM.

        Args:
            intent: The recognized intent
            tool_name: Name of the MCP tool to call
            tool_schema: Input schema of the MCP tool
            user_message: Original user message
            context: Optional context (conversation history, patient info, etc.)
            existing_params: Parameters already extracted by orchestrator

        Returns:
            ExtractionResult with extracted parameters or error info
        """
        try:
            # Build the prompt
            schema_desc = self._build_tool_schema_description(tool_name, tool_schema)
            required_params = self._get_required_params(tool_schema)

            context_str = ""
            if context:
                context_str = f"\n\nContext information:\n{json.dumps(context, ensure_ascii=False, indent=2)}"

            existing_str = ""
            if existing_params:
                existing_str = f"\n\nAlready extracted parameters:\n{json.dumps(existing_params, ensure_ascii=False, indent=2)}"

            user_prompt = f"""Please extract the parameters required for API call from the following information:

Intent: {intent}

{schema_desc}

Required parameter paths: {required_params}

User message: "{user_message}"{context_str}{existing_str}

Please analyze and extract all required parameters. If required parameters cannot be found, list them in missing_required."""

            messages = [
                SystemMessage(content=self.SYSTEM_PROMPT),
                HumanMessage(content=user_prompt)
            ]

            # Call LLM
            model = self._get_chat_model()
            response = await model.ainvoke(messages)
            response_text = str(response.content)

            logger.info(f"LLM extraction response: {response_text}")

            # Parse response
            result = self._parse_extraction_response(response_text, existing_params)

            # Validate required parameters
            if result.missing_required:
                result.success = False
                result.error_message = self._build_missing_params_message(
                    result.missing_required, intent
                )

            return result

        except Exception as e:
            logger.error(f"Error extracting parameters: {e}", exc_info=True)
            return ExtractionResult(
                success=False,
                parameters={},
                missing_required=[],
                error_message=f"Parameter extraction failed: {str(e)}"
            )

    def _parse_extraction_response(
        self,
        response_text: str,
        existing_params: Optional[Dict[str, Any]] = None
    ) -> ExtractionResult:
        """Parse LLM response into ExtractionResult.

        Args:
            response_text: Raw LLM response
            existing_params: Existing parameters to merge

        Returns:
            Parsed ExtractionResult
        """
        try:
            # Extract JSON from response
            text = response_text.strip()
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0]
            elif "```" in text:
                text = text.split("```")[1].split("```")[0]

            data = json.loads(text.strip())

            # Merge with existing parameters
            extracted = data.get("extracted_parameters", {})
            if existing_params:
                # Existing params take precedence only if not empty
                for key, value in existing_params.items():
                    if value is not None and value != "":
                        extracted[key] = value

            missing = data.get("missing_required", [])

            return ExtractionResult(
                success=len(missing) == 0,
                parameters=extracted,
                missing_required=missing
            )

        except (json.JSONDecodeError, KeyError, IndexError) as e:
            logger.error(f"Failed to parse extraction response: {e}")
            return ExtractionResult(
                success=False,
                parameters=existing_params or {},
                missing_required=[],
                error_message=f"Failed to parse extraction result: {str(e)}"
            )

    def _build_missing_params_message(
        self,
        missing_params: List[str],
        intent: str
    ) -> str:
        """Build a user-friendly error message for missing parameters.

        Args:
            missing_params: List of missing parameter names
            intent: The intent being processed

        Returns:
            User-friendly error message
        """
        param_names = {
            "pathParameters.id": "ID",
            "patient_id": "Patient ID",
            "order_id": "Order ID",
            "id": "ID",
            "name": "Name",
        }

        friendly_names = [
            param_names.get(p, p) for p in missing_params
        ]

        intent_names = {
            "get_patient": "Get Patient Info",
            "get_order": "Get Order Info",
            "search_patient": "Search Patient",
            "create_order": "Create Order",
        }

        intent_name = intent_names.get(intent, intent)

        return (
            f"Cannot execute '{intent_name}' operation, missing required information: {', '.join(friendly_names)}. "
            f"Please provide the required information and try again."
        )
