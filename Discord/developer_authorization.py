# Copyright (c) 2026 Quello. All rights reserved.
"""Backward-compatible import path for the Developer Team helpers.

The implementation lives in ``core.developer_authorization``; this module only
re-exports it so the bot's startup diagnostics and the Dashboard API share one
role-mapping implementation.
"""
from core.developer_authorization import (  # noqa: F401
    CONSOLE_ROLES,
    build_developer_team_role_map,
    build_developer_team_roster,
    build_developer_team_snapshot,
    has_console_access,
    log_developer_team_diagnostics,
)
