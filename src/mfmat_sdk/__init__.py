"""Apache-2.0 Python SDK & MCP Bridge for MFMAT (Multi-Fundamental Matrix)."""

__version__ = "0.2.0"

from .agent_tools import (
    AgentToolDispatcher,
    export_anthropic_tools,
    export_openai_function_tools,
)
from .client import (
    AsyncMfmatClient,
    MfmatApiError,
    MfmatAuthError,
    MfmatClient,
    MfmatRateLimitError,
    MfmatUnavailableError,
    MfmatValidationError,
)
from .mcp_session import (
    LocalDemoMcpServer,
    MfmatMcpSession,
    mcp_tool_definitions,
)
from .schemas import (
    FACTOR_MATRIX_SCHEMA_VERSION,
    FactorMatrixRequest,
    FactorMatrixSnapshot,
    PointInTimeAuditReport,
    PointInTimeAuditRequest,
    PointInTimeRow,
    SplitOverlapAuditReport,
    SplitOverlapAuditRequest,
    SplitSpanRow,
)
from .synthetic import (
    evaluate_point_in_time_local,
    evaluate_split_overlap_local,
    synthetic_factor_matrix_snapshot,
    synthetic_point_in_time_cases,
    synthetic_split_overlap_cases,
)

__all__ = [
    "__version__",
    "AgentToolDispatcher",
    "AsyncMfmatClient",
    "FACTOR_MATRIX_SCHEMA_VERSION",
    "FactorMatrixRequest",
    "FactorMatrixSnapshot",
    "LocalDemoMcpServer",
    "MfmatApiError",
    "MfmatAuthError",
    "MfmatClient",
    "MfmatMcpSession",
    "MfmatRateLimitError",
    "MfmatUnavailableError",
    "MfmatValidationError",
    "PointInTimeAuditReport",
    "PointInTimeAuditRequest",
    "PointInTimeRow",
    "SplitOverlapAuditReport",
    "SplitOverlapAuditRequest",
    "SplitSpanRow",
    "evaluate_point_in_time_local",
    "evaluate_split_overlap_local",
    "export_anthropic_tools",
    "export_openai_function_tools",
    "mcp_tool_definitions",
    "synthetic_factor_matrix_snapshot",
    "synthetic_point_in_time_cases",
    "synthetic_split_overlap_cases",
]
