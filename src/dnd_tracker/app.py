"""Keyboard-driven terminal UI for D&D combat tracker using Textual."""

import asyncio
import time
from typing import List, Optional, Union

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import DataTable, Footer, Header, Input, Label, Button
from textual.screen import ModalScreen
from textual.events import Key
from textual import on


from dnd_tracker.character import Character, PlayerCharacter, NPC
from dnd_tracker.config import load_players_config


class InitiativeDialog(ModalScreen):
    """Dialog for setting character initiative."""

    BINDINGS = [
        ("escape", "app.pop_screen", "Close"),
        ("enter", "submit_dialog", "Submit"),
    ]

    def __init__(self, character_name: str, current_initiative: int, **kwargs) -> None:
        super().__init__(**kwargs)
        self.character_name = character_name
        self.current_initiative = current_initiative

    def compose(self) -> ComposeResult:
        yield Label(f"Set initiative for: {self.character_name}", id="dialog-title")
        yield Input(
            placeholder=f"Enter initiative (current: {self.current_initiative})",
            value=str(self.current_initiative),
            id="initiative-input",
        )
        yield Horizontal(
            Button("Cancel", variant="default", id="cancel-button"),
            Button("Set", variant="primary", id="set-button"),
            id="button-container",
        )

    @on(Button.Pressed, "#set-button")
    async def on_set_pressed(self) -> None:
        input_widget = self.query_one("#initiative-input", Input)
        try:
            value = int(input_widget.value)
            self.dismiss(value)
        except ValueError:
            input_widget.value = str(self.current_initiative)

    @on(Button.Pressed, "#cancel-button")
    async def on_cancel_pressed(self) -> None:
        self.dismiss(None)

    def action_submit_dialog(self) -> None:
        """Submit the dialog with the current value."""
        input_widget = self.query_one("#initiative-input", Input)
        try:
            value = int(input_widget.value)
            self.dismiss(value)
        except ValueError:
            input_widget.value = str(self.current_initiative)


class AddNPCDialog(ModalScreen):
    """Dialog for adding a new NPC."""

    BINDINGS = [
        ("escape", "app.pop_screen", "Close"),
        ("ctrl+j", "submit_dialog", "Submit"),
    ]

    def compose(self) -> ComposeResult:
        yield Label("Add New Character", id="dialog-title")
        yield Input(placeholder="Name", id="name-input")
        yield Input(placeholder="Initiative", id="initiative-input")
        yield Input(placeholder="Health", id="health-input")
        yield Input(placeholder="Max Health", id="max-health-input")
        yield Horizontal(
            Button("Cancel", variant="default", id="cancel-button"),
            Button("Add", variant="primary", id="add-button"),
            id="button-container",
        )

    @on(Button.Pressed, "#add-button")
    async def on_add_pressed(self) -> None:
        name_input = self.query_one("#name-input", Input)
        init_input = self.query_one("#initiative-input", Input)
        health_input = self.query_one("#health-input", Input)
        max_health_input = self.query_one("#max-health-input", Input)

        name = name_input.value.strip()
        if not name:
            return

        try:
            initiative = int(init_input.value) if init_input.value.strip() else 0
            health = int(health_input.value) if health_input.value.strip() else 10
            max_health = int(max_health_input.value) if max_health_input.value.strip() else 10

            self.dismiss({
                "name": name,
                "initiative": initiative,
                "health": health,
                "max_health": max_health,
            })
        except ValueError:
            pass

    @on(Button.Pressed, "#cancel-button")
    async def on_cancel_pressed(self) -> None:
        self.dismiss(None)

    def action_submit_dialog(self) -> None:
        """Submit the dialog with the current values."""
        name_input = self.query_one("#name-input", Input)
        init_input = self.query_one("#initiative-input", Input)
        health_input = self.query_one("#health-input", Input)
        max_health_input = self.query_one("#max-health-input", Input)

        name = name_input.value.strip()
        if not name:
            return

        try:
            initiative = int(init_input.value) if init_input.value.strip() else 0
            health = int(health_input.value) if health_input.value.strip() else 10
            max_health = int(max_health_input.value) if max_health_input.value.strip() else 10

            self.dismiss({
                "name": name,
                "initiative": initiative,
                "health": health,
                "max_health": max_health,
            })
        except ValueError:
            pass


class HealthDialog(ModalScreen):
    """Dialog for modifying NPC health."""

    BINDINGS = [("escape", "app.pop_screen", "Close")]

    def __init__(self, character_name: str, **kwargs) -> None:
        super().__init__(**kwargs)
        self.character_name = character_name

    def compose(self) -> ComposeResult:
        yield Label(
            f"Modify health for: {self.character_name}",
            id="dialog-title"
        )
        yield Label("Enter +X to heal, -X to damage", id="dialog-hint")
        yield Input(placeholder="+10 or -5", id="health-input")
        yield Horizontal(
            Button("Cancel", variant="default", id="cancel-button"),
            Button("Apply", variant="primary", id="apply-button"),
            id="button-container",
        )

    @on(Input.Submitted, "#health-input")
    async def on_input_submitted(self) -> None:
        await self.apply_value()

    @on(Button.Pressed, "#apply-button")
    async def on_apply_pressed(self) -> None:
        await self.apply_value()

    async def apply_value(self) -> None:
        input_widget = self.query_one("#health-input", Input)
        value_str = input_widget.value.strip()
        try:
            value = int(value_str)
            self.dismiss(value)
        except ValueError:
            pass

    @on(Button.Pressed, "#cancel-button")
    async def on_cancel_pressed(self) -> None:
        self.dismiss(None)


class DNDTrackerApp(App):
    """Main application for D&D combat tracker."""

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("k", "move_selection('up')", "Move up"),
        ("j", "move_selection('down')", "Move down"),
        ("up", "move_selection('up')", "Move up"),
        ("down", "move_selection('down')", "Move down"),
        ("G", "move_to_bottom", "Go to bottom"),
        ("+", "modify_health_dialog(1)", "Modify health (+1 dialog)"),
        ("-", "modify_health_dialog(-1)", "Modify health (-1 dialog)"),
        ("i", "set_initiative_dialog", "Set initiative"),
        ("a", "add_npc_dialog", "Add character"),
    ]

    CSS = """
    DataTable {
        height: 1fr;
    }
    DataTable > .datatable--header {
        background: $panel;
        text-style: bold;
    }
    DataTable > .datatable--fixed-header {
        background: $panel;
    }
    DataTable > .datatable--cursor-cell {
        background: $accent;
        text-style: bold;
    }
    DataTable > .datatable--cursor-row {
        background: $accent-lighten-2;
    }
    #dialog-title {
        margin: 1 0;
        text-align: center;
        text-style: bold;
    }
    #dialog-hint {
        margin: 0 0 1 0;
        text-style: italic;
        color: $text-muted;
    }
    #button-container {
        height: 3;
        margin-top: 1;
    }
    #button-container Button {
        width: 1fr;
    }
    Vertical {
        padding: 1;
    }
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.characters: List[Union[PlayerCharacter, NPC]] = []
        self.player_characters: List[PlayerCharacter] = []
        self.last_d_key_time: float = 0.0
        self.pending_dd: bool = False
        self.dd_reset_task: Optional[asyncio.Task] = None
        self.last_g_key_time: float = 0.0
        self.pending_gg: bool = False
        self.gg_reset_task: Optional[asyncio.Task] = None

    def compose(self) -> ComposeResult:
        yield Header()
        yield DataTable(id="tracker-table")
        yield Footer()

    def on_mount(self) -> None:
        """Load player characters and initialize the table."""
        # Load player characters from config
        self.player_characters = load_players_config()
        self.characters = list(self.player_characters)

        # Setup table
        table = self.query_one(DataTable)
        table.add_column("Name", width=25)
        table.add_column("Initiative", width=12)
        table.add_column("Health", width=15)

        table.cursor_type = "row"
        table.zebra_stripes = True

        self.refresh_table()

    def on_key(self, event: Key) -> None:
        """Handle key events for 'dd' and 'gg' commands."""
        if event.character == "d":
            current_time = time.time()
            if self.pending_dd and (current_time - self.last_d_key_time) < 0.5:
                # Second keypress within 0.5 seconds - it's 'dd'
                self.remove_selected_character()
                self.pending_dd = False
                event.stop()
            else:
                # First keypress
                self.pending_dd = True
                self.last_d_key_time = current_time

                # Cancel any existing reset task
                if self.dd_reset_task and not self.dd_reset_task.done():
                    self.dd_reset_task.cancel()

                # Schedule reset of pending flag
                async def reset_pending():
                    try:
                        await asyncio.sleep(0.5)
                        self.pending_dd = False
                    except asyncio.CancelledError:
                        pass

                self.dd_reset_task = asyncio.create_task(reset_pending())
        elif event.character == "g":
            current_time = time.time()
            if self.pending_gg and (current_time - self.last_g_key_time) < 0.5:
                # Second keypress within 0.5 seconds - it's 'gg'
                table = self.query_one(DataTable)
                if table.row_count > 0:
                    table.move_cursor(row=0)
                self.pending_gg = False
                event.stop()
            else:
                # First keypress
                self.pending_gg = True
                self.last_g_key_time = current_time

                # Cancel any existing reset task
                if self.gg_reset_task and not self.gg_reset_task.done():
                    self.gg_reset_task.cancel()

                # Schedule reset of pending flag
                async def reset_pending():
                    try:
                        await asyncio.sleep(0.5)
                        self.pending_gg = False
                    except asyncio.CancelledError:
                        pass

                self.gg_reset_task = asyncio.create_task(reset_pending())
        elif event.character:
            # Any other character key resets the dd and gg detection
            self.pending_dd = False
            self.pending_gg = False

    def refresh_table(self) -> None:
        """Refresh the DataTable with current character data."""
        table = self.query_one(DataTable)
        table.clear()

        # Sort characters by initiative (higher first)
        sorted_characters = sorted(
            self.characters, key=lambda c: (-c.initiative, c.name)
        )

        for character in sorted_characters:
            health_str = ""
            if isinstance(character, NPC):
                if not character.is_alive():
                    health_str = "[red]DEAD[/red]"
                elif character.is_bloodied():
                    health_str = f"[yellow]{character.health}/{character.max_health}[/yellow]"
                else:
                    health_str = f"{character.health}/{character.max_health}"
            else:
                health_str = "-"

            table.add_row(
                character.name,
                str(character.initiative),
                health_str,
            )
        
        # Move cursor to first row if available
        if table.row_count > 0:
            table.move_cursor(row=0)

    def get_selected_character(self) -> Optional[Union[PlayerCharacter, NPC]]:
        """Get the character at the currently selected row."""
        table = self.query_one(DataTable)
        if table.row_count == 0:
            return None

        cursor_row = table.cursor_row
        if cursor_row < 0:
            return None

        # Get sorted list matching display order
        sorted_characters = sorted(
            self.characters, key=lambda c: (-c.initiative, c.name)
        )

        if cursor_row < len(sorted_characters):
            return sorted_characters[cursor_row]
        return None

    def action_move_selection(self, direction: str) -> None:
        """Move selection up or down."""
        table = self.query_one(DataTable)
        if direction == "up":
            table.move_cursor(row=table.cursor_row - 1)
        elif direction == "down":
            table.move_cursor(row=table.cursor_row + 1)

    def action_move_to_top(self) -> None:
        """Move cursor to the top of the table."""
        table = self.query_one(DataTable)
        if table.row_count > 0:
            table.move_cursor(row=0)

    def action_move_to_bottom(self) -> None:
        """Move cursor to the bottom of the table."""
        table = self.query_one(DataTable)
        if table.row_count > 0:
            table.move_cursor(row=table.row_count - 1)

    def action_set_initiative_dialog(self) -> None:
        """Open dialog to set selected character's initiative."""
        character = self.get_selected_character()
        if character:
            self.push_screen(
                InitiativeDialog(character.name, character.initiative),
                self.set_initiative_callback,
            )

    def set_initiative_callback(self, new_initiative: Optional[int]) -> None:
        """Callback for initiative dialog."""
        if new_initiative is not None:
            character = self.get_selected_character()
            if character:
                character.set_initiative(new_initiative)
                self.refresh_table()

    def action_modify_health_dialog(self, default_delta: int = 0) -> None:
        """Open dialog to modify NPC health."""
        character = self.get_selected_character()
        if character and isinstance(character, NPC):
            self.push_screen(
                HealthDialog(character.name),
                lambda value: self.modify_health_callback(value, character),
            )
        else:
            self.notify("Select an NPC to modify health", severity="warning")

    def modify_health_callback(
        self, delta: Optional[int], character: NPC
    ) -> None:
        """Callback for health modification dialog."""
        if delta is not None:
            character.modify_health(delta)
            self.refresh_table()

    def action_add_npc_dialog(self) -> None:
        """Open dialog to add a new NPC."""
        self.push_screen(AddNPCDialog(), self.add_npc_callback)

    def add_npc_callback(self, result: Optional[dict]) -> None:
        """Callback for the add NPC dialog."""
        if result and isinstance(result, dict):
            npc = NPC(
                name=result.get("name", "Unknown"),
                initiative=result.get("initiative", 0),
                health=result.get("health", 10),
                max_health=result.get("max_health", 10),
            )
            self.characters.append(npc)
            self.refresh_table()
            self.notify(f"Added {npc.name} to tracker")

    def remove_selected_character(self) -> None:
        """Remove the selected NPC from the tracker."""
        character = self.get_selected_character()
        if character and isinstance(character, NPC):
            # Remove NPC from characters list using 'is' for identity comparison
            self.characters = [c for c in self.characters if c is not character]
            self.refresh_table()
            self.notify(f"Removed {character.name} from tracker")
        elif character and isinstance(character, PlayerCharacter):
            # Don't remove player characters
            self.notify("Cannot remove player characters from config", severity="warning")


def main() -> None:
    """Main entry point for the application."""
    app = DNDTrackerApp()
    app.run()


if __name__ == "__main__":
    main()
