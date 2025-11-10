from dataclasses import dataclass
from typing import Dict

class Constants:
    EMPTY_KEY = ""
    # Severity   
    S1_KEY = "Severity - S1"
    S2_KEY = "Severity - S2"
    S3_KEY = "Severity - S3"
    
    # Importance
    I0_KEY = "Importance - I0"
    I1_KEY = "Importance - I1"
    I2_KEY = "Importance - I2"
    I3_KEY = "Importance - I3"
    
    # Effort
    E_LOW_KEY = "Effort - Low"
    E_MEDIUM_KEY = "Effort - Medium"
    E_HIGH_KEY = "Effort - High"
    E_VERY_HIGH_KEY = "Effort - Very High"
    E_UNKNOWN_KEY = "Effort - Unknown"
    # Tags
    CUSTOMER = "customer"
    COMMUNITY = "community"
    BUG = "bug"
    FEATURE = "feature"
    INCREMENTAL = "incremental"
    NON_INCREMENTAL = "non-incremental"


SEVERITY_MAP = {    
    Constants.S1_KEY: 2,
    Constants.S2_KEY: 4,
    Constants.S3_KEY: 6,
}

IMPORTANCE_MAP = {
    Constants.I0_KEY: 2,
    Constants.I1_KEY: 4,
    Constants.I2_KEY: 6,
    Constants.I3_KEY: 8,
}

EFFORT_MAP = {
    Constants.E_LOW_KEY: 1,
    Constants.E_MEDIUM_KEY: 2,
    Constants.E_HIGH_KEY: 6,
    Constants.E_VERY_HIGH_KEY: 8,
    Constants.E_UNKNOWN_KEY: 4,
}


