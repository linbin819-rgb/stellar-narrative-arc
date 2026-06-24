"""Narrative engine – core simulation loop components."""

from app.engine.orchestrator import Orchestrator, EventBus
from app.engine.personality import PersonalityModel
from app.engine.emotion import EmotionState
from app.engine.relationship import RelationshipEngine
from app.engine.memory import MemorySystem
from app.engine.conflict import (
    ConflictManager,
    ConflictDetector,
    ConflictResolver,
    ConflictType,
)
from app.engine.goals import GoalTree, GoalNode, GoalGenerator, GoalType
from app.engine.plot import PlotManager, PlotArc, PlotDetector, ForeshadowManager, PlotPusher
from app.engine.consistency import ConsistencyChecker, ConsistencyReport, ConsistencyIssue, Severity

__all__ = [
    "Orchestrator",
    "EventBus",
    "PersonalityModel",
    "EmotionState",
    "RelationshipEngine",
    "MemorySystem",
    # Phase 2-1: Conflict
    "ConflictManager",
    "ConflictDetector",
    "ConflictResolver",
    "ConflictType",
    # Phase 2-2: Goals
    "GoalTree",
    "GoalNode",
    "GoalGenerator",
    "GoalType",
    # Phase 2-5: Plot
    "PlotManager",
    "PlotArc",
    "PlotDetector",
    "ForeshadowManager",
    "PlotPusher",
    # Phase 2-8: Consistency
    "ConsistencyChecker",
    "ConsistencyReport",
    "ConsistencyIssue",
    "Severity",
]
