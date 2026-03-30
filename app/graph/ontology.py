# app/graph/ontology.py

"""
PRISM Ontology Definitions
Basel 3.1 Deterministic Knowledge Graph Schema
"""


# =========================
# NODE LABELS
# =========================

class Labels:
    REGULATION = "Regulation"
    SECTION = "Section"
    RULE = "Rule"
    CLAUSE = "Clause"
    OBLIGATION = "Obligation"
    RISK_TYPE = "RiskType"
    CAPITAL_METRIC = "CapitalMetric"
    REPORTING_TEMPLATE = "ReportingTemplate"
    REPORTING_CELL = "ReportingCell"


# =========================
# RELATIONSHIP TYPES
# =========================

class Relationships:
    CONTAINS = "CONTAINS"
    IMPOSES = "IMPOSES"
    CALCULATES = "CALCULATES"
    MAPS_TO = "MAPS_TO"
    AMENDS = "AMENDS"