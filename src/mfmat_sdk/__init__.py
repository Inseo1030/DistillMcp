"""Apache-2.0 Python SDK, CI Gate & MCP Bridge for MFMAT (Multi-Fundamental Matrix)."""

__version__ = "0.3.0"

from .agent_tools import (
    AgentToolDispatcher,
    export_anthropic_tools,
    export_openai_function_tools,
)
from .ci_gate import run_ci_gate
from .client import (
    AsyncMfmatClient,
    MfmatApiError,
    MfmatAuthError,
    MfmatClient,
    MfmatConflictError,
    MfmatForbiddenError,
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
    CallReceipt,
    FactorMatrixRequest,
    FactorMatrixSnapshot,
    PointInTimeAuditReport,
    PointInTimeAuditRequest,
    PointInTimeRow,
    SplitOverlapAuditReport,
    SplitOverlapAuditRequest,
    SplitSpanRow,
    VintageAsOfAuditReport,
    VintageAsOfAuditRequest,
    VintageAsOfRow,
)
from .synthetic import (
    evaluate_point_in_time_local,
    evaluate_split_overlap_local,
    evaluate_vintage_asof_local,
    synthetic_factor_matrix_snapshot,
    synthetic_point_in_time_cases,
    synthetic_split_overlap_cases,
    synthetic_vintage_asof_cases,
)

__all__ = [
    "__version__",
    "AgentToolDispatcher",
    "AsyncMfmatClient",
    "CallReceipt",
    "FACTOR_MATRIX_SCHEMA_VERSION",
    "FactorMatrixRequest",
    "FactorMatrixSnapshot",
    "LocalDemoMcpServer",
    "MfmatApiError",
    "MfmatAuthError",
    "MfmatClient",
    "MfmatConflictError",
    "MfmatForbiddenError",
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
    "VintageAsOfAuditReport",
    "VintageAsOfAuditRequest",
    "VintageAsOfRow",
    "evaluate_point_in_time_local",
    "evaluate_split_overlap_local",
    "evaluate_vintage_asof_local",
    "export_anthropic_tools",
    "export_openai_function_tools",
    "mcp_tool_definitions",
    "run_ci_gate",
    "synthetic_factor_matrix_snapshot",
    "synthetic_point_in_time_cases",
    "synthetic_split_overlap_cases",
    "synthetic_vintage_asof_cases",
]
