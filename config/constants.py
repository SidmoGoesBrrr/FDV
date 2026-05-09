INCOME_LABELS = {
    1: "Poor",
    2: "Lower-Middle",
    3: "Middle",
    4: "Upper-Middle",
    5: "High",
    6: "Very High",
}

NWCAT_LABELS = {
    1: "Bottom 25%",
    2: "Lower-Middle",
    3: "Middle",
    4: "Upper-Middle",
    5: "Top 10%",
}

ASSET_LABELS = {
    "cat_liquid":     "Liquid Savings",
    "cat_stocks":     "Stocks & Mutual Funds",
    "cat_bonds":      "Bonds",
    "cat_retirement": "Retirement Accounts",
    "cat_insurance":  "Life Insurance & Annuities",
    "cat_home":       "Primary Home",
    "cat_other_re":   "Other Real Estate",
    "cat_business":   "Business Equity",
    "cat_vehicles":   "Vehicles",
    "cat_other":      "Other Assets",
}

INCOME_COLORS = {
    1: "#264653",
    2: "#2a9d8f",
    3: "#e9c46a",
    4: "#f4a261",
    5: "#e76f51",
    6: "#8b1a1a",
}

NWCAT_COLORS = {
    1: "#264653",
    2: "#2a9d8f",
    3: "#e9c46a",
    4: "#f4a261",
    5: "#e63946",
}

RISK_COLORS = {
    "Risky":    "#e63946",
    "Moderate": "#f4a261",
    "Safe":     "#2a9d8f",
}

ASSET_COLORS = {
    "cat_liquid":     "#48cae4",
    "cat_stocks":     "#e63946",
    "cat_bonds":      "#4361ee",
    "cat_retirement": "#7b2d8b",
    "cat_insurance":  "#06d6a0",
    "cat_home":       "#f4a261",
    "cat_other_re":   "#e9c46a",
    "cat_business":   "#e76f51",
    "cat_vehicles":   "#adb5bd",
    "cat_other":      "#6c757d",
}

RISKY_CATS    = ["cat_stocks", "cat_business", "cat_other_re"]
SAFE_CATS     = ["cat_liquid", "cat_bonds", "cat_insurance", "cat_home"]
MODERATE_CATS = ["cat_retirement", "cat_vehicles", "cat_other"]

INCOME_BRACKET_LABELS = {
    1: "< $27k",
    2: "$27k–$52k",
    3: "$52k–$90k",
    4: "$90k–$150k",
    5: "$150k–$250k",
    6: "$250k+",
}

# SCF AGECL codes
AGE_LABELS = {
    1: "Under 35",
    2: "35–44",
    3: "45–54",
    4: "55–64",
    5: "65–74",
    6: "75 and older",
}

AGE_COLORS = {
    1: "#48cae4",
    2: "#0096c7",
    3: "#0077b6",
    4: "#023e8a",
    5: "#7209b7",
    6: "#560bad",
}

# SCF EDCL codes
EDU_LABELS = {
    1: "No High School",
    2: "High School Diploma",
    3: "Some College",
    4: "College Degree+",
}

EDU_COLORS = {
    1: "#e63946",
    2: "#f4a261",
    3: "#2a9d8f",
    4: "#264653",
}

# Maps dimension key → (SCF column, label dict, color dict, subtitle hint)
DIMENSION_CONFIG = {
    "Income Class": {
        "col":     "INCCAT",
        "labels":  INCOME_LABELS,
        "colors":  INCOME_COLORS,
        "hint":    "Household income bracket",
        "sublabels": INCOME_BRACKET_LABELS,
    },
    "Age Group": {
        "col":     "AGECL",
        "labels":  AGE_LABELS,
        "colors":  AGE_COLORS,
        "hint":    "Age of household head",
        "sublabels": None,
    },
    "Education Level": {
        "col":     "EDCL",
        "labels":  EDU_LABELS,
        "colors":  EDU_COLORS,
        "hint":    "Highest education of household head",
        "sublabels": None,
    },
}
