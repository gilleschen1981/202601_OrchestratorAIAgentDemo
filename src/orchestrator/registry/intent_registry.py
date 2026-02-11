"""Intent Registry - loads and manages intent definitions from JSON files."""

import json
import logging
from pathlib import Path

from orchestrator.models.intent import IntentCategory, IntentDefinition

logger = logging.getLogger(__name__)


class IntentRegistry:
    """Registry for managing intent definitions loaded from JSON files."""

    def __init__(self, config_dir: Path | str | None = None):
        """Initialize the intent registry.

        Args:
            config_dir: Path to config directory. Defaults to project config/.
        """
        if config_dir is None:
            config_dir = Path(__file__).parent.parent.parent.parent / "config"
        self._config_dir = Path(config_dir)
        self._intents: dict[str, IntentDefinition] = {}
        self._categories: dict[str, IntentCategory] = {}
        self._intents_by_category: dict[str, list[str]] = {}

    @property
    def intents_dir(self) -> Path:
        """Path to intents configuration directory."""
        return self._config_dir / "intents"

    @property
    def categories_dir(self) -> Path:
        """Path to categories configuration directory."""
        return self._config_dir / "categories"

    def load(self) -> None:
        """Load all intents and categories from config files."""
        self._load_categories()
        self._load_intents()
        logger.info(
            f"Loaded {len(self._intents)} intents in {len(self._categories)} categories"
        )

    def _load_categories(self) -> None:
        """Load category definitions from categories.json."""
        categories_file = self.categories_dir / "categories.json"
        if not categories_file.exists():
            logger.warning(f"Categories file not found: {categories_file}")
            return

        with open(categories_file, encoding="utf-8") as f:
            data = json.load(f)

        for cat_data in data.get("categories", []):
            category = IntentCategory(**cat_data)
            self._categories[category.name] = category
            self._intents_by_category[category.name] = []

        logger.info(f"Loaded {len(self._categories)} categories")

    def _load_intents(self) -> None:
        """Load intent definitions from all JSON files in intents directory."""
        if not self.intents_dir.exists():
            logger.warning(f"Intents directory not found: {self.intents_dir}")
            return

        for intent_file in self.intents_dir.glob("*.json"):
            self._load_intent_file(intent_file)

    def _load_intent_file(self, file_path: Path) -> None:
        """Load intents from a single JSON file."""
        try:
            with open(file_path, encoding="utf-8") as f:
                data = json.load(f)

            intents_data = data.get("intents", [])
            for intent_data in intents_data:
                intent = IntentDefinition(**intent_data)
                self._intents[intent.id] = intent

                # Index by category
                if intent.category in self._intents_by_category:
                    self._intents_by_category[intent.category].append(intent.id)
                else:
                    self._intents_by_category[intent.category] = [intent.id]

            logger.debug(f"Loaded {len(intents_data)} intents from {file_path.name}")

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in {file_path}: {e}")
        except Exception as e:
            logger.error(f"Error loading {file_path}: {e}")

    def reload(self) -> None:
        """Reload all intents and categories (hot reload support)."""
        self._intents.clear()
        self._categories.clear()
        self._intents_by_category.clear()
        self.load()

    def get_intent(self, intent_id: str) -> IntentDefinition | None:
        """Get an intent by ID."""
        return self._intents.get(intent_id)

    def get_all_intents(self) -> list[IntentDefinition]:
        """Get all registered intents."""
        return list(self._intents.values())

    def get_intents_by_category(self, category: str) -> list[IntentDefinition]:
        """Get all intents in a category."""
        intent_ids = self._intents_by_category.get(category, [])
        return [self._intents[iid] for iid in intent_ids if iid in self._intents]

    def get_category(self, category_name: str) -> IntentCategory | None:
        """Get a category by name."""
        return self._categories.get(category_name)

    def get_all_categories(self) -> list[IntentCategory]:
        """Get all registered categories."""
        return list(self._categories.values())

    def get_intents_for_llm(self, categories: list[str] | None = None) -> str:
        """Format intents as text for LLM context.

        Args:
            categories: Optional list of categories to filter by.

        Returns:
            Formatted string with intent definitions.
        """
        if categories:
            intents = []
            for cat in categories:
                intents.extend(self.get_intents_by_category(cat))
        else:
            intents = self.get_all_intents()

        lines = []
        for intent in intents:
            lines.append(f"Intent: {intent.id}")
            lines.append(f"  Category: {intent.category}")
            lines.append(f"  Description: {intent.description}")
            if intent.examples:
                lines.append(f"  Examples: {', '.join(intent.examples[:3])}")
            lines.append("")

        return "\n".join(lines)

    def get_categories_for_llm(self) -> str:
        """Format categories as text for LLM context."""
        lines = []
        for category in self.get_all_categories():
            lines.append(f"- {category.name}: {category.description}")
        return "\n".join(lines)
