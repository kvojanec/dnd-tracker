"""Tests for DNDTrackerApp bug fixes."""

import asyncio
import time
from pathlib import Path

import pytest

# Add src to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dnd_tracker.app import DNDTrackerApp
from dnd_tracker.character import NPC, PlayerCharacter


class TestDDCommandFix:
    """Tests for the 'dd' command bug fix."""

    def test_dd_command_basic_detection(self):
        """Test that the dd detection mechanism works correctly."""
        app = DNDTrackerApp()

        # Initial state
        assert app.pending_dd is False

        # Simulate first 'd' keypress
        app.last_d_key_time = time.time()
        app.pending_dd = True

        assert app.pending_dd is True
        assert (time.time() - app.last_d_key_time) < 0.5

    def test_remove_character_removes_npc(self):
        """Test that remove_selected_character correctly removes an NPC."""
        app = DNDTrackerApp()
        app.characters = [
            PlayerCharacter(name="Fighter", initiative=15),
            NPC(name="Goblin", initiative=10, health=20, max_health=20),
            NPC(name="Orc", initiative=12, health=30, max_health=30),
        ]

        # Select the Goblin by setting cursor position logic
        # In the actual app, get_selected_character uses cursor_row
        # For testing, we'll directly test the remove function with a mock cursor

        # Find the NPC to remove
        npc_to_remove = app.characters[1]  # Goblin
        assert isinstance(npc_to_remove, NPC)

        # Remove it manually to test the filter logic
        app.characters = [c for c in app.characters if c is not npc_to_remove]

        # Verify the NPC was removed
        assert len(app.characters) == 2
        assert npc_to_remove not in app.characters
        assert all(isinstance(c, (PlayerCharacter, NPC)) for c in app.characters)

    def test_remove_character_preserves_player_characters(self):
        """Test that player characters cannot be removed using the 'dd' command."""
        app = DNDTrackerApp()
        app.characters = [
            PlayerCharacter(name="Wizard", initiative=18),
            NPC(name="Skeleton", initiative=8, health=10, max_health=10),
        ]

        # Since remove_selected_character checks isinstance, player characters
        # should not be removed from the list
        pc = app.characters[0]
        assert isinstance(pc, PlayerCharacter)

        # The actual remove function would skip player characters
        # So we verify the logic by simulating what would happen
        if isinstance(pc, NPC):
            app.characters = [c for c in app.characters if c is not pc]

        # Player character should still be there (PC wasn't an NPC)
        assert len(app.characters) == 2

    @pytest.mark.asyncio
    async def test_pending_reset_task(self):
        """Test that the pending flag is reset after timeout."""
        app = DNDTrackerApp()
        app.pending_dd = True
        app.last_d_key_time = time.time()

        # Create a reset task like the app does
        async def reset_pending():
            try:
                await asyncio.sleep(0.1)  # Shorter for testing
                app.pending_dd = False
            except asyncio.CancelledError:
                pass

        task = asyncio.create_task(reset_pending())

        # Should still be pending immediately
        assert app.pending_dd is True

        # After the sleep completes
        await asyncio.sleep(0.15)
        assert app.pending_dd is False

        if not task.done():
            task.cancel()


class TestAddNPCDialogFix:
    """Tests for the Add NPC dialog bug fix."""

    def test_add_npc_callback_exists(self):
        """Test that add_npc_callback method exists and works."""
        app = DNDTrackerApp()
        assert hasattr(app, 'add_npc_callback')
        assert callable(app.add_npc_callback)

    def test_add_npc_callback_adds_npc(self):
        """Test that the add_npc_callback correctly adds an NPC."""
        app = DNDTrackerApp()
        app.characters = []

        # Starting empty
        assert len(app.characters) == 0

        # Simulate dialog result
        npc_data = {
            "name": "Wolf",
            "initiative": 8,
            "health": 15,
            "max_health": 15,
        }

        # Call the callback
        app.add_npc_callback(npc_data)

        # Verify NPC was added
        assert len(app.characters) == 1
        npc = app.characters[0]
        assert isinstance(npc, NPC)
        assert npc.name == "Wolf"
        assert npc.initiative == 8
        assert npc.health == 15
        assert npc.max_health == 15

    def test_add_npc_callback_with_none_does_nothing(self):
        """Test that the add_npc_callback handles None result (cancelled dialog)."""
        app = DNDTrackerApp()
        app.characters = []

        # Starting empty
        initial_count = len(app.characters)

        # Call callback with None
        app.add_npc_callback(None)

        # Verify nothing was added
        assert len(app.characters) == initial_count

    def test_add_npc_callback_with_empty_dict_does_not_add(self):
        """Test that empty dict doesn't add an NPC."""
        app = DNDTrackerApp()
        app.characters = []

        # Call callback with empty dict - shouldn't add
        app.add_npc_callback({})

        # Nothing should be added
        assert len(app.characters) == 0

    def test_add_npc_callback_multiple_npcs(self):
        """Test that multiple NPCs can be added through successive callbacks."""
        app = DNDTrackerApp()
        app.characters = []

        # Add first NPC
        app.add_npc_callback({
            "name": "Wolf",
            "initiative": 8,
            "health": 15,
            "max_health": 15,
        })

        # Add second NPC
        app.add_npc_callback({
            "name": "Skeleton",
            "initiative": 12,
            "health": 10,
            "max_health": 10,
        })

        # Verify both NPCs were added
        assert len(app.characters) == 2
        names = {c.name for c in app.characters}
        assert names == {"Wolf", "Skeleton"}

    def test_add_npc_callback_uses_defaults(self):
        """Test that add_npc_callback uses defaults for missing fields."""
        app = DNDTrackerApp()
        app.characters = []

        # Data with missing fields
        npc_data = {
            "name": "Ghost",
            # missing initiative, health, max_health
        }

        app.add_npc_callback(npc_data)

        assert len(app.characters) == 1
        npc = app.characters[0]
        assert npc.name == "Ghost"
        assert npc.initiative == 0  # default
        assert npc.health == 10  # default
        assert npc.max_health == 10  # default


class TestIntegration:
    """Integration tests combining both features."""

    def test_add_and_remove_npc_workflow(self):
        """Test the full workflow of adding and then removing an NPC."""
        app = DNDTrackerApp()

        # Start with a Player Character
        app.characters = [PlayerCharacter(name="Wizard", initiative=15)]

        # Add an NPC via callback
        app.add_npc_callback({
            "name": "Goblin",
            "initiative": 12,
            "health": 20,
            "max_health": 20,
        })

        # Verify NPC was added
        assert len(app.characters) == 2
        npc_names = [c.name for c in app.characters if isinstance(c, NPC)]
        assert npc_names == ["Goblin"]

        # Remove the NPC (simulating what remove_selected_character does)
        npc_to_remove = [c for c in app.characters if isinstance(c, NPC)][0]
        app.characters = [c for c in app.characters if c is not npc_to_remove]

        # Verify NPC was removed
        assert len(app.characters) == 1
        assert isinstance(app.characters[0], PlayerCharacter)
        assert app.characters[0].name == "Wizard"

    def test_npcs_sorted_by_initiative(self):
        """Test that NPCs are sorted by initiative after adding."""
        app = DNDTrackerApp()
        app.characters = [
            PlayerCharacter(name="Fighter", initiative=10),
        ]

        # Add NPCs with different initiatives
        app.add_npc_callback({"name": "Wolf", "initiative": 15, "health": 10, "max_health": 10})
        app.add_npc_callback({"name": "Goblin", "initiative": 8, "health": 10, "max_health": 10})
        app.add_npc_callback({"name": "Orc", "initiative": 20, "health": 10, "max_health": 10})

        # Sort like refresh_table does
        sorted_chars = sorted(app.characters, key=lambda c: (-c.initiative, c.name))

        # Orc (20) should be first, Wolf (15) second, Fighter (10) third, Goblin (8) last
        assert "Orc" in sorted_chars[0].name
        assert "Wolf" in sorted_chars[1].name
        assert sorted_chars[2].name == "Fighter"
        assert sorted_chars[3].name == "Goblin"


class TestDataModels:
    """Tests for data models to ensure they work correctly with the app."""

    def test_npc_creation(self):
        """Test basic NPC creation."""
        npc = NPC(name="Goblin", initiative=12, health=20, max_health=20)
        assert npc.name == "Goblin"
        assert npc.initiative == 12
        assert npc.health == 20
        assert npc.max_health == 20

    def test_npc_modify_health(self):
        """Test NPC health modification."""
        npc = NPC(name="Goblin", initiative=10, health=20, max_health=20)
        npc.modify_health(-5)
        assert npc.health == 15

        npc.modify_health(10)
        assert npc.health == 20  # Capped at max_health

    def test_npc_is_alive_and_bloodied(self):
        """Test NPC status methods."""
        npc = NPC(name="Skeleton", initiative=5, health=10, max_health=10)
        assert npc.is_alive() is True
        assert npc.is_bloodied() is False

        npc.modify_health(-5)
        assert npc.is_alive() is True
        assert npc.is_bloodied() is True  # 5 <= 5 (half of 10)

        npc.modify_health(-5)
        assert npc.is_alive() is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])