"""Central model name constants.

Always import model names from here — never hardcode strings in business logic.
"""

# Primary model: best tool use and instruction following
CLAUDE_SONNET = "claude-sonnet-4-6"

# Faster / cheaper model for simpler tasks
CLAUDE_HAIKU = "claude-haiku-4-5-20251001"

# Most capable model for the hardest tasks
CLAUDE_OPUS = "claude-opus-4-6"

# Default used throughout the codebase
DEFAULT_MODEL = CLAUDE_SONNET
