"""A2A protocol endpoint for DSCoreMCP Agent.

This module handles A2A (Agent-to-Agent) protocol requests and routes them
to the appropriate MCP tools. When required parameters are missing,
it uses LLM-based extraction to attempt to extract them from the user
message and context.
"""
from fastapi import APIRouter, Depends
from agents.base import A2ATask, A2ATaskResult
from agents.dscore_mcp.mcp import MCPClient
from agents.dscore_mcp.llm import ParameterExtractor
from agents.dscore_mcp.api.dependencies import get_mcp_client, get_parameter_extractor
from typing import Optional
from datetime import datetime, timedelta
import logging
import json

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/agent/task", response_model=A2ATaskResult)
async def handle_task(
    task: A2ATask,
    mcp_client: MCPClient = Depends(get_mcp_client),
    parameter_extractor: ParameterExtractor = Depends(get_parameter_extractor)
) -> A2ATaskResult:
    """
    Handle A2A task by calling MCP tools.

    Uses LLM-based parameter extraction when orchestrator-provided
    parameters are insufficient for the MCP tool.

    Args:
        task: A2A task from orchestrator
        mcp_client: MCP client instance
        parameter_extractor: LLM-based parameter extractor

    Returns:
        Task execution result
    """
    try:
        logger.info(f"Handling task {task.task_id} with intent {task.intent}")

        # Special handling for analyze_order intent
        if task.intent == "analyze_order":
            return await _handle_analyze_order(task, mcp_client)

        # Inject intent-specific defaults before transformation/extraction
        if task.intent == "delete_order":
            task.input.setdefault("state", "CANCELED")

        # Map intent to MCP tool
        tool_name = _map_intent_to_tool(task.intent)

        if not tool_name:
            logger.warning(f"Unknown intent: {task.intent}")
            return A2ATaskResult(
                task_id=task.task_id,
                status="failed",
                error=f"Unknown intent: {task.intent}",
                message=f"Intent '{task.intent}' is not mapped to any MCP tool"
            )

        # Verify tool exists and get schema
        tool_def = await mcp_client.get_tool_by_name(tool_name)
        if not tool_def:
            logger.error(f"MCP tool '{tool_name}' not found")
            return A2ATaskResult(
                task_id=task.task_id,
                status="failed",
                error=f"MCP tool '{tool_name}' not found",
                message=f"The tool '{tool_name}' is not available on the MCP server"
            )

        # Get tool schema
        tool_schema = tool_def.get("inputSchema", {})

        # First, try traditional parameter transformation
        try:
            mcp_arguments = _transform_input_to_mcp_args(tool_name, task.input)
            logger.info(f"Transformed arguments for '{tool_name}': {mcp_arguments}")
        except ValueError as e:
            # Traditional transformation failed (missing required params)
            # Try LLM-based extraction as fallback
            logger.info(
                f"Traditional transformation failed: {e}. "
                f"Attempting LLM-based parameter extraction..."
            )

            extraction_result = await _extract_parameters_with_llm(
                parameter_extractor=parameter_extractor,
                intent=task.intent,
                tool_name=tool_name,
                tool_schema=tool_schema,
                task=task
            )

            if not extraction_result.success:
                # Extraction failed - return error to orchestrator
                logger.warning(
                    f"Parameter extraction failed for {tool_name}: "
                    f"{extraction_result.error_message}"
                )
                return A2ATaskResult(
                    task_id=task.task_id,
                    status="failed",
                    error="missing_parameters",
                    result=extraction_result.to_dict(),
                    message=extraction_result.error_message
                )

            # Use extracted parameters
            mcp_arguments = _transform_extracted_to_mcp_args(
                tool_name, extraction_result.parameters
            )
            logger.info(f"LLM extracted arguments for '{tool_name}': {mcp_arguments}")

        # Call MCP tool
        result = await mcp_client.call_tool(
            tool_name=tool_name,
            arguments=mcp_arguments
        )

        # Generate human-readable message from result
        message = _generate_response_message(tool_name, result)

        return A2ATaskResult(
            task_id=task.task_id,
            status="completed",
            result=result,
            message=message
        )

    except Exception as e:
        logger.error(f"Error handling task {task.task_id}: {e}", exc_info=True)
        return A2ATaskResult(
            task_id=task.task_id,
            status="failed",
            error=str(e),
            message=f"Failed to execute task: {str(e)}"
        )


async def _extract_parameters_with_llm(
    parameter_extractor: ParameterExtractor,
    intent: str,
    tool_name: str,
    tool_schema: dict,
    task: A2ATask
):
    """
    Extract parameters using LLM-based extractor.

    Args:
        parameter_extractor: The parameter extractor instance
        intent: The recognized intent
        tool_name: MCP tool name
        tool_schema: MCP tool input schema
        task: The A2A task

    Returns:
        ExtractionResult
    """
    # Get user message from task input or context
    user_message = (
        task.input.get("user_message") or
        task.input.get("message") or
        (task.context.get("last_message") if task.context else None) or
        ""
    )

    # Get context for extraction
    context = {}
    if task.context:
        if "patient_info" in task.context:
            context["patient_info"] = task.context["patient_info"]
        if "conversation_history" in task.context:
            # Only include last few messages
            history = task.context["conversation_history"][-5:]
            context["conversation_history"] = history

    return await parameter_extractor.extract_parameters(
        intent=intent,
        tool_name=tool_name,
        tool_schema=tool_schema,
        user_message=user_message,
        context=context if context else None,
        existing_params=task.input
    )


def _transform_extracted_to_mcp_args(tool_name: str, extracted_params: dict) -> dict:
    """
    Transform LLM-extracted parameters to MCP tool argument format.

    The LLM may return parameters in MCP format (pathParameters, queryParameters, body)
    or in a flat structure. This function detects the format and handles accordingly.

    Args:
        tool_name: MCP tool name
        extracted_params: Parameters extracted by LLM

    Returns:
        Transformed arguments for MCP tool
    """
    # Check if LLM already extracted params in MCP format
    mcp_keys = {"pathParameters", "queryParameters", "body"}
    if mcp_keys & set(extracted_params.keys()):
        # Parameters are already in MCP format, return directly
        return {k: v for k, v in extracted_params.items() if k in mcp_keys}

    # Otherwise, delegate to traditional transformation
    return _transform_input_to_mcp_args(tool_name, extracted_params)


def _generate_response_message(tool_name: str, result: dict) -> str:
    """
    Generate a human-readable message from MCP tool result.

    Args:
        tool_name: MCP tool name
        result: MCP tool result

    Returns:
        Human-readable message
    """
    import json

    # Extract text content from result
    content_list = result.get("content", [])
    if not content_list:
        if tool_name == "ds_core_api_ds_service_change_state":
            return "Order state changed successfully."
        return f"Operation completed, but no data returned."

    # Get the first text content
    text_content = None
    for item in content_list:
        if item.get("type") == "text":
            text_content = item.get("text")
            break

    if not text_content:
        return f"Operation completed."

    # Try to parse as JSON
    try:
        data = json.loads(text_content)
    except json.JSONDecodeError:
        return text_content

    # Generate message based on tool type
    if tool_name == "ga_pms_search_patient":
        total = data.get("total", 0)
        if total == 0:
            return "No matching patients found."

        entries = data.get("entry", [])
        if not entries:
            return f"Found {total} patients, but no detailed information available."

        # Format patient list
        patients = []
        for entry in entries[:5]:  # Limit to 5 patients
            resource = entry.get("resource", {})
            names = resource.get("name", [])
            patient_name = "Unknown"
            if names:
                family = names[0].get("family", "")
                given = names[0].get("given", [])
                given_str = " ".join(given) if given else ""
                patient_name = f"{given_str} {family}".strip()

            patient_id = resource.get("id", "Unknown")
            gender = resource.get("gender", "Unknown")
            birth_date = resource.get("birthDate", "Unknown")

            patients.append(
                f"- **{patient_name}** (ID: {patient_id})\n"
                f"  Gender: {gender}, Birth Date: {birth_date}"
            )

        result_str = "\n".join(patients)
        if total > 5:
            result_str += f"\n\n...and {total - 5} more patients"

        return f"Found {total} patients:\n\n{result_str}"

    elif tool_name == "ga_pms_ds_service_get_patient":
        names = data.get("name", [])
        patient_name = "Unknown"
        if names:
            family = names[0].get("family", "")
            given = names[0].get("given", [])
            given_str = " ".join(given) if given else ""
            patient_name = f"{given_str} {family}".strip()

        return (
            f"Patient Information:\n"
            f"- Name: {patient_name}\n"
            f"- ID: {data.get('id', 'Unknown')}\n"
            f"- Gender: {data.get('gender', 'Unknown')}\n"
            f"- Birth Date: {data.get('birthDate', 'Unknown')}"
        )

    elif tool_name == "ds_core_api_ds_service_list_orders":
        orders = data.get("orders", [])
        if not orders:
            return "No orders found."

        # Format order list with state
        order_lines = []
        for order in orders:
            order_id = order.get("name", order.get("id", "Unknown"))
            state = order.get("state", "Unknown")
            order_lines.append(f"- **{order_id}**: {state}")

        result_str = "\n".join(order_lines)
        return f"Found {len(orders)} orders:\n\n{result_str}"

    elif tool_name == "ds_core_api_ds_service_list_digital_impressions":
        impressions = data.get("digitalImpressions", [])
        if not impressions:
            return "No digital impressions found."

        di_lines = []
        for di in impressions:
            di_id = di.get("name", di.get("id", "Unknown"))
            create_time = di.get("createTime", "")
            patient = di.get("patient", {})
            patient_name = ""
            if patient:
                given = patient.get("givenName", "")
                family = patient.get("familyName", "")
                patient_name = f"{given} {family}".strip()
            line = f"- **{di_id}**"
            if patient_name:
                line += f" | Patient: {patient_name}"
            if create_time:
                line += f" | Created: {create_time[:10]}"
            di_lines.append(line)

        result_str = "\n".join(di_lines)
        return f"Found {len(impressions)} digital impressions:\n\n{result_str}"

    elif tool_name == "ds_core_api_ds_service_list_dicom_studies":
        studies = data.get("dicomStudies", [])
        if not studies:
            return "No DICOM studies found."

        study_lines = []
        for study in studies:
            study_id = study.get("name", study.get("id", "Unknown"))
            create_time = study.get("createTime", "")
            patient = study.get("patient", {})
            patient_name = ""
            if patient:
                given = patient.get("givenName", "")
                family = patient.get("familyName", "")
                patient_name = f"{given} {family}".strip()
            line = f"- **{study_id}**"
            if patient_name:
                line += f" | Patient: {patient_name}"
            if create_time:
                line += f" | Created: {create_time[:10]}"
            study_lines.append(line)

        result_str = "\n".join(study_lines)
        return f"Found {len(studies)} DICOM studies:\n\n{result_str}"

    elif tool_name == "ds_core_api_ds_service_get_order":
        order_id = data.get("id", "Unknown")
        state = data.get("state", "Unknown")
        return f"Order {order_id} status: {state}"

    elif tool_name == "ds_core_api_ds_service_change_state":
        error = data.get("error")
        if error:
            return f"Failed to change order state: {error}"
        return "Order state changed successfully."

    elif tool_name == "ga_pms_ds_service_create_patient":
        patient_id = data.get("id", "Unknown")
        return f"Patient created successfully, ID: {patient_id}"

    elif tool_name == "ga_pms_ds_service_update_patient":
        patient_id = data.get("id", "Unknown")
        return f"Patient {patient_id} updated successfully."

    # Default: return a generic message with data summary
    return f"Operation completed. Response data: {json.dumps(data, ensure_ascii=False)[:500]}"


def _transform_input_to_mcp_args(tool_name: str, input_data: dict) -> dict:
    """
    Transform Orchestrator input parameters to MCP tool argument format.

    MCP tools expect specific parameter structures like:
    - queryParameters: for query string parameters
    - pathParameters: for URL path parameters
    - body: for request body

    Args:
        tool_name: MCP tool name
        input_data: Input from orchestrator (extracted parameters)

    Returns:
        Transformed arguments for MCP tool
    """
    # Patient search
    if tool_name == "ga_pms_search_patient":
        patient_name = input_data.get("patient_name") or input_data.get("name")
        patient_id = input_data.get("patient_id")
        card_ids = input_data.get("card_ids")

        query_params = {}
        if patient_name:
            query_params["name"] = f"name:contains={patient_name}"
        if card_ids:
            query_params["cardIDs"] = card_ids

        return {"queryParameters": query_params} if query_params else {}

    # Get patient by ID
    if tool_name == "ga_pms_ds_service_get_patient":
        patient_id = input_data.get("patient_id") or input_data.get("id")
        if not patient_id:
            raise ValueError("patient_id is required for get_patient. Please provide a valid patient ID.")
        return {"pathParameters": {"id": patient_id}}

    # List orders
    if tool_name == "ds_core_api_ds_service_list_orders":
        query_params = {}
        if input_data.get("page_size"):
            query_params["pageSize"] = input_data["page_size"]
        if input_data.get("filter"):
            query_params["filter"] = input_data["filter"]
        if input_data.get("state"):
            query_params["filter"] = f'state = "{input_data["state"]}"'
        return {"queryParameters": query_params} if query_params else {}

    # Get order by ID
    if tool_name == "ds_core_api_ds_service_get_order":
        order_id = input_data.get("order_id") or input_data.get("id")
        if not order_id:
            raise ValueError("order_id is required for get_order. Please provide a valid order ID.")
        return {"pathParameters": {"order": order_id}}

    # Create patient
    if tool_name == "ga_pms_ds_service_create_patient":
        body = {
            "id": input_data.get("patient_id") or input_data.get("id"),
            "gender": input_data.get("gender", "unknown"),
            "identifier": input_data.get("identifier", []),
            "name": []
        }
        # Build name structure
        if input_data.get("family_name") or input_data.get("given_name"):
            name_entry = {}
            if input_data.get("family_name"):
                name_entry["family"] = input_data["family_name"]
            if input_data.get("given_name"):
                name_entry["given"] = [input_data["given_name"]]
            body["name"].append(name_entry)
        if input_data.get("birth_date"):
            body["birthDate"] = input_data["birth_date"]
        return {"body": body}

    # Update patient
    if tool_name == "ga_pms_ds_service_update_patient":
        patient_id = input_data.get("patient_id") or input_data.get("id")
        if not patient_id:
            raise ValueError("patient_id is required for update_patient. Please provide a valid patient ID.")
        body = {
            "gender": input_data.get("gender", "unknown"),
            "identifier": input_data.get("identifier", []),
            "name": []
        }
        if input_data.get("family_name") or input_data.get("given_name"):
            name_entry = {}
            if input_data.get("family_name"):
                name_entry["family"] = input_data["family_name"]
            if input_data.get("given_name"):
                name_entry["given"] = [input_data["given_name"]]
            body["name"].append(name_entry)
        return {
            "pathParameters": {"id": patient_id},
            "body": body
        }

    # Change order state (used by delete_order intent to cancel)
    if tool_name == "ds_core_api_ds_service_change_state":
        order_id = input_data.get("order_id") or input_data.get("id")
        if not order_id:
            raise ValueError("order_id is required for change_state. Please provide a valid order ID.")
        state = input_data.get("state", "CANCELED")
        return {
            "pathParameters": {"order": order_id},
            "body": {"state": state}
        }

    # Default: pass through as-is (for tools that may accept flat structure)
    # Remove non-parameter fields
    filtered = {k: v for k, v in input_data.items()
                if k not in ("message", "user_message") and v is not None}
    return filtered


def _map_intent_to_tool(intent: str) -> Optional[str]:
    """
    Map Orchestrator intent to MCP tool name.

    This mapping should match your MCP server's available tools.
    Update this mapping based on actual MCP tools.

    Args:
        intent: Intent ID from orchestrator

    Returns:
        MCP tool name or None
    """
    intent_to_tool = {
        # Order management
        "create_order": "ds_core_api_ds_service_create_order",
        "get_order": "ds_core_api_ds_service_get_order",
        "update_order": "ds_core_api_ds_service_update_order",
        "list_orders": "ds_core_api_ds_service_list_orders",
        "delete_order": "ds_core_api_ds_service_change_state",  # No direct delete; cancel order via change_state

        # Digital impression management
        "list_di": "ds_core_api_ds_service_list_digital_impressions",

        # DICOM study management
        "list_dicom": "ds_core_api_ds_service_list_dicom_studies",

        # Patient management
        "get_patient": "ga_pms_ds_service_get_patient",
        "search_patient": "ga_pms_search_patient",
        "create_patient": "ga_pms_ds_service_create_patient",
        "update_patient": "ga_pms_ds_service_update_patient",

        # Treatment management (if needed later)
        # "create_treatment_plan": "create_treatment_plan",

        # Add more mappings as needed based on MCP server capabilities
    }
    return intent_to_tool.get(intent)


async def _handle_analyze_order(task: A2ATask, mcp_client: MCPClient) -> A2ATaskResult:
    """
    Handle analyze_order intent.

    This function:
    1. Calls the list_orders MCP tool
    2. Analyzes the response to extract state, updateTime, and shipping fields
    3. Generates a report of orders that are in REQUESTED state and overdue (>10 days)
    4. Returns the report

    Args:
        task: A2A task from orchestrator
        mcp_client: MCP client instance

    Returns:
        Task execution result with analysis report
    """
    try:
        # Get days threshold from input, default to 10
        days_threshold = task.input.get("days_threshold", 10)

        # Step 1: Call list_orders MCP tool
        logger.info("Calling list_orders for order analysis")
        list_orders_result = await mcp_client.call_tool(
            tool_name="ds_core_api_ds_service_list_orders",
            arguments={"queryParameters": {"pageSize": 1000}}  # Get all orders
        )

        # Extract orders from result
        content_list = list_orders_result.get("content", [])
        if not content_list:
            return A2ATaskResult(
                task_id=task.task_id,
                status="completed",
                result={"total_orders": 0, "overdue_orders": [], "overdue_count": 0},
                message="No order data found."
            )

        # Parse JSON content
        text_content = None
        for item in content_list:
            if item.get("type") == "text":
                text_content = item.get("text")
                break

        if not text_content:
            return A2ATaskResult(
                task_id=task.task_id,
                status="completed",
                result={"total_orders": 0, "overdue_orders": [], "overdue_count": 0},
                message="Order data format error, unable to parse."
            )

        orders_data = json.loads(text_content)
        orders = orders_data.get("orders", [])

        if not orders:
            return A2ATaskResult(
                task_id=task.task_id,
                status="completed",
                result={"total_orders": 0, "overdue_orders": [], "overdue_count": 0},
                message="No orders currently."
            )

        # Step 2 & 3: Analyze orders and find overdue ones
        now = datetime.now()
        threshold_date = now - timedelta(days=days_threshold)
        overdue_orders = []

        for order in orders:
            state = order.get("state", "")
            update_time_str = order.get("updateTime", "")
            shipping = order.get("shipping", {})

            # Check if state is REQUESTED
            if state != "REQUESTED":
                continue

            # Parse updateTime and check if overdue
            if update_time_str:
                try:
                    # Handle ISO format with timezone (e.g., "2024-01-15T10:30:00Z")
                    update_time_str_clean = update_time_str.replace("Z", "+00:00")
                    if "." in update_time_str_clean:
                        # Handle milliseconds
                        update_time = datetime.fromisoformat(
                            update_time_str_clean.split(".")[0]
                        )
                    else:
                        update_time = datetime.fromisoformat(
                            update_time_str_clean.split("+")[0]
                        )

                    if update_time < threshold_date:
                        days_overdue = (now - update_time).days
                        overdue_orders.append({
                            "order_id": order.get("name", order.get("id", "unknown")),
                            "state": state,
                            "updateTime": update_time_str,
                            "shipping": shipping,
                            "days_overdue": days_overdue
                        })
                except (ValueError, TypeError) as e:
                    logger.warning(f"Failed to parse updateTime '{update_time_str}': {e}")
                    continue

        # Step 4: Generate report
        total_orders = len(orders)
        overdue_count = len(overdue_orders)

        # Sort by days overdue (most overdue first)
        overdue_orders.sort(key=lambda x: x.get("days_overdue", 0), reverse=True)

        # Generate human-readable report
        report_lines = [
            f"## Order Analysis Report",
            f"",
            f"**Total Orders**: {total_orders}",
            f"**Overdue Orders**: {overdue_count} (REQUESTED status exceeding {days_threshold} days)",
            f"",
        ]

        if overdue_orders:
            report_lines.append("### Overdue Orders List")
            report_lines.append("")
            for idx, order in enumerate(overdue_orders[:20], 1):  # Limit to 20
                shipping_info = order.get("shipping", {})
                shipping_method = shipping_info.get("method", "Unknown")
                report_lines.append(
                    f"{idx}. **Order ID**: {order['order_id']}\n"
                    f"   - Status: {order['state']}\n"
                    f"   - Updated: {order['updateTime']}\n"
                    f"   - Days Overdue: {order['days_overdue']} days\n"
                    f"   - Shipping Method: {shipping_method}"
                )
            if overdue_count > 20:
                report_lines.append(f"\n... and {overdue_count - 20} more overdue orders")
        else:
            report_lines.append("✓ No overdue orders found. All REQUESTED orders are within normal processing time.")

        report = "\n".join(report_lines)

        return A2ATaskResult(
            task_id=task.task_id,
            status="completed",
            result={
                "total_orders": total_orders,
                "overdue_orders": overdue_orders,
                "overdue_count": overdue_count,
                "days_threshold": days_threshold
            },
            message=report
        )

    except Exception as e:
        logger.error(f"Error analyzing orders: {e}", exc_info=True)
        return A2ATaskResult(
            task_id=task.task_id,
            status="failed",
            error=str(e),
            message=f"Error analyzing orders: {str(e)}"
        )
