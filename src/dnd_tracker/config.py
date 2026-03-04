"""Configuration loading for D&D tracker."""

from pathlib import Path
from typing import List, Dict, Any, Optional

import yaml

from dnd_tracker.character import PlayerCharacter


def load_players_config(
    config_path: Optional[Path] = None,
) -> List[PlayerCharacter]:
    """Load player characters from the configuration file.

    Args:
        config_path: Path to the players.yaml file. If None, looks for
                     players.yaml in the current working directory.

    Returns:
        List of PlayerCharacter objects loaded from the config.

    Raises:
        FileNotFoundError: If the config file does not exist.
        yaml.YAMLError: If the config file is invalid YAML.
    """
    if config_path is None:
        config_path = Path.cwd() / "players.yaml"

    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    player_data: List[Dict[str, Any]] = config.get("player_characters", [])

    player_characters = [
        PlayerCharacter(name=p["name"], initiative=p["initiative"])
        for p in player_data
    ]

    return player_characters