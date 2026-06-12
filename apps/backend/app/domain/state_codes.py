"""India GST state-code mapping (VP-2).

Maps the state names that appear in platform reports to their 2-digit GST
state codes. Sources: GSTN portal, GST Act Schedule.
"""

# Amazon B2C uses uppercase full state names (e.g. "ANDHRA PRADESH").
# Keys are normalised to uppercase; values are the 2-digit codes.
STATE_NAME_TO_CODE: dict[str, str] = {
    "JAMMU AND KASHMIR": "01",
    "HIMACHAL PRADESH": "02",
    "PUNJAB": "03",
    "CHANDIGARH": "04",
    "UTTARAKHAND": "05",
    "HARYANA": "06",
    "DELHI": "07",
    "RAJASTHAN": "08",
    "UTTAR PRADESH": "09",
    "BIHAR": "10",
    "SIKKIM": "11",
    "ARUNACHAL PRADESH": "12",
    "NAGALAND": "13",
    "MANIPUR": "14",
    "MIZORAM": "15",
    "TRIPURA": "16",
    "MEGHALAYA": "17",
    "ASSAM": "18",
    "WEST BENGAL": "19",
    "JHARKHAND": "20",
    "ODISHA": "21",
    "CHATTISGARH": "22",
    "CHHATTISGARH": "22",
    "MADHYA PRADESH": "23",
    "GUJARAT": "24",
    "DADRA AND NAGAR HAVELI AND DAMAN AND DIU": "26",
    "DADRA AND NAGAR HAVELI": "26",
    "DAMAN AND DIU": "26",
    "MAHARASHTRA": "27",
    "ANDHRA PRADESH": "37",
    "KARNATAKA": "29",
    "GOA": "30",
    "LAKSHADWEEP": "31",
    "KERALA": "32",
    "TAMIL NADU": "33",
    "PUDUCHERRY": "34",
    "ANDAMAN AND NICOBAR ISLANDS": "35",
    "TELANGANA": "36",
    "LADAKH": "38",
}

# Union territories (UTGST applies instead of SGST for intra-state)
UNION_TERRITORIES: frozenset[str] = frozenset(
    {
        "04",  # Chandigarh
        "26",  # Dadra and Nagar Haveli and Daman and Diu
        "31",  # Lakshadweep
        "34",  # Puducherry
        "35",  # Andaman and Nicobar Islands
        "38",  # Ladakh
    }
)


def state_name_to_code(name: str) -> str | None:
    """Return 2-digit GST state code for a state name, or None if unknown."""
    return STATE_NAME_TO_CODE.get(name.strip().upper())


def gstin_state_code(gstin: str) -> str:
    """Extract the 2-digit state code from the first 2 characters of a GSTIN."""
    return gstin[:2]
