import re
import easyocr


# ============================================================
# OCR READER
# ============================================================

reader = easyocr.Reader(["en"], gpu=False)


# ============================================================
# OCR CLEANING
# ============================================================

def clean_ocr_text(text):
    """Clean common OCR mistakes without changing medicine names."""

    replacements = {
        # Common strength OCR errors
        "50Omg": "500mg",
        "5OOmg": "500mg",
        "500m9": "500mg",
        "500mJ": "500mg",
        "10m9": "10mg",
        "10mJ": "10mg",
        "100O IU": "1000 IU",
        "100O": "1000",
        "io00 |U": "1000 IU",
        "io00 IU": "1000 IU",
        "i000 IU": "1000 IU",
        "1000 |U": "1000 IU",

        # Dosage OCR errors
        "Tab1et": "Tablet",
        "tab1et": "tablet",
        "TabIet": "Tablet",
        "Capsu1e": "Capsule",
        "capSu1e": "capsule",
        "CapsuIe": "Capsule",

        # Frequency OCR errors
        "da;l ly": "daily",
        "da;lly": "daily",
        "dai ly": "daily",
        "a fter": "after",
        "be fore": "before",

        # Common OCR symbol
        "|U": "IU",
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# ============================================================
# MEDICINE NAME NORMALIZATION
# ============================================================

def normalize_medicine_name(name):
    """Clean a dynamically detected medicine name."""

    name = name.strip()

    # Remove row numbers such as 1. / 2) / 3.
    name = re.sub(r"^\s*\d+\s*[.)]?\s*", "", name)

    # Remove unwanted punctuation but keep useful characters
    name = re.sub(r"[^\w\s.\-]", " ", name)

    # Normalize spaces
    name = re.sub(r"\s+", " ", name)

    return name.strip()


# ============================================================
# TABLE HEADER DETECTION
# ============================================================

def find_table_header(text):
    """
    Detect the supported standardized table header.

    Supported format:
    Medicine Quantity Dosage Frequency
    """

    pattern = re.compile(
        r"\bMedicine\b.*?"
        r"\bQuantity\b.*?"
        r"\bDosage\b.*?"
        r"\bFrequency\b",
        re.IGNORECASE,
    )

    return pattern.search(text)


# ============================================================
# DOSAGE DETECTION
# ============================================================

DOSAGE_PATTERN = re.compile(
    r"\b("
    r"tablets?|"
    r"capsules?|"
    r"syrup|"
    r"injections?|"
    r"drops?|"
    r"cream|"
    r"ointments?|"
    r"powder|"
    r"solution|"
    r"patch"
    r")\b",
    re.IGNORECASE,
)


def find_dosage(text):
    """Return the first supported dosage form."""

    match = DOSAGE_PATTERN.search(text)

    if not match:
        return None

    dosage = match.group(1).lower()

    # Convert plural forms to singular
    if dosage.endswith("s") and dosage not in {"drops"}:
        dosage = dosage[:-1]

    return dosage


# ============================================================
# STRENGTH DETECTION
# ============================================================

STRENGTH_PATTERN = re.compile(
    r"\b\d+(?:\.\d+)?\s*"
    r"(?:mg|g|mcg|IU|ml|mL)\b",
    re.IGNORECASE,
)


def find_strengths(text):
    """Find all medicine strengths in the standardized table."""

    return list(STRENGTH_PATTERN.finditer(text))


# ============================================================
# FREQUENCY PATTERNS
# ============================================================

FREQUENCY_PATTERNS = [
    (r"\btwice\s+daily\b", "twice daily"),
    (r"\bonce\s+daily\b", "once daily"),
    (r"\bthrice\s+daily\b", "thrice daily"),
    (r"\bonce\s+a\s+day\b", "once a day"),
    (r"\btwice\s+a\s+day\b", "twice a day"),
    (r"\bthree\s+times\s+a\s+day\b", "three times a day"),
    (r"\bafter\s+food\b", "after food"),
    (r"\bbefore\s+food\b", "before food"),
    (r"\bat\s+night\b", "at night"),
    (r"\bin\s+the\s+morning\b", "in the morning"),
    (r"\bonce\b", "once"),
    (r"\btwice\b", "twice"),
    (r"\bthrice\b", "thrice"),
]


def find_frequency(text):
    """
    Find a supported frequency instruction.

    The longest/more specific patterns are checked first.
    """

    for pattern, canonical in FREQUENCY_PATTERNS:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE,
        )

        if match:
            return canonical

    return None


# ============================================================
# MEDICINE NAME EXTRACTION
# ============================================================

def extract_medicine_name(prefix, previous_strength_end=None):
    """
    Extract the medicine name immediately before a strength.

    For the first row:
        table header is removed.

    For later rows:
        everything before the last frequency instruction belongs
        to the previous row, so only the text after that frequency
        is treated as the next medicine name.
    """

    prefix = prefix.strip()

    # Remove table header words if they are present.
    header_match = find_table_header(prefix)

    if header_match:
        prefix = prefix[
            header_match.end():
        ].strip()

    # Remove metadata before the table if it leaked into the prefix.
    prefix = re.split(
        r"\b(?:Notes?|Doctor|Dr\.?|Refill|Signature|Reg\.?|Registration)\b",
        prefix,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0].strip()

    # For rows after the first, find the LAST supported frequency.
    # Everything after it is the next medicine name.
    last_frequency_end = -1

    for pattern, _ in FREQUENCY_PATTERNS:

        matches = list(
            re.finditer(
                pattern,
                prefix,
                re.IGNORECASE,
            )
        )

        if matches:
            last_frequency_end = max(
                last_frequency_end,
                matches[-1].end(),
            )

    if last_frequency_end >= 0:
        prefix = prefix[
            last_frequency_end:
        ].strip()

    # Remove the previous row's quantity/dosage if any remains.
    prefix = re.sub(
        r"\b\d+\b\s*"
        r"(?:tablets?|capsules?|units?|pills?|syrup|"
        r"injections?|drops?|cream|ointments?|powder|"
        r"solution|patch)?\s*$",
        "",
        prefix,
        flags=re.IGNORECASE,
    )

    # Remove row number at the beginning.
    prefix = re.sub(
        r"^\s*\d+\s*[.)]?\s*",
        "",
        prefix,
    )

    return normalize_medicine_name(prefix)


# ============================================================
# ROW BODY EXTRACTION
# ============================================================

def extract_row_data(body):
    """
    Extract quantity, dosage and frequency from one medicine row.

    Example body:
        20 capsule Twice daily
    """

    body = body.strip()

    # Quantity
    quantity_match = re.search(
        r"\b(\d+)\b",
        body,
    )

    if not quantity_match:
        return None

    quantity = int(
        quantity_match.group(1)
    )

    if quantity <= 0:
        return None

    # Dosage
    dosage = find_dosage(body)

    if not dosage:
        return None

    # Frequency
    frequency = find_frequency(body)

    if not frequency:
        return None

    return {
        "quantity": quantity,
        "dosage": dosage,
        "frequency": frequency,
    }


# ============================================================
# DYNAMIC STANDARD TABLE PARSER
# ============================================================

def parse_dynamic_table(text):
    """
    Parse ONLY the standardized MediCare+ prescription format.

    Supported structure:

    Medicine Quantity Dosage Frequency

    Medicine A 500mg 20 tablet Twice daily
    Medicine B 250mg 30 capsule Once daily

    Medicine names are never hardcoded.
    """

    text = clean_ocr_text(text)

    header_match = find_table_header(text)

    if not header_match:
        return []

    table_text = text[
        header_match.end():
    ].strip()

    # Find every strength.
    # Each strength marks the medicine/row because our
    # standardized format requires:
    # Medicine Name + Strength.
    strength_matches = find_strengths(
        table_text
    )

    if not strength_matches:
        return []

    medicines = []

    for index, strength_match in enumerate(
        strength_matches
    ):

        # ----------------------------------------------------
        # MEDICINE NAME
        # ----------------------------------------------------

        prefix = table_text[
            :strength_match.start()
        ]

        medicine_name = extract_medicine_name(
            prefix
        )

        # A medicine name must contain actual text.
        if not medicine_name:
            continue

        # ----------------------------------------------------
        # STRENGTH
        # ----------------------------------------------------

        strength = strength_match.group(
            0
        ).strip()

        # Normalize spacing in strength.
        strength = re.sub(
            r"\s+",
            " ",
            strength,
        )

        # Standardize unit casing.
        strength = re.sub(
            r"(?i)\bmg\b",
            "mg",
            strength,
        )

        strength = re.sub(
            r"(?i)\bmcg\b",
            "mcg",
            strength,
        )

        strength = re.sub(
            r"(?i)\bml\b",
            "ml",
            strength,
        )

        strength = re.sub(
            r"(?i)\biu\b",
            "IU",
            strength,
        )

        strength = re.sub(
            r"(?i)\bg\b",
            "g",
            strength,
        )

        full_medicine_name = (
            f"{medicine_name} {strength}"
        )

        # ----------------------------------------------------
        # CURRENT ROW BODY
        # ----------------------------------------------------

        body_start = (
            strength_match.end()
        )

        if index + 1 < len(
            strength_matches
        ):

            body_end = (
                strength_matches[
                    index + 1
                ].start()
            )

        else:

            body_end = len(
                table_text
            )

        body = table_text[
            body_start:body_end
        ].strip()

        # ----------------------------------------------------
        # Remove trailing notes/doctor information
        # from last row
        # ----------------------------------------------------

        body = re.split(
            r"\b(?:Notes?|Doctor|Dr\.?|Refill|Signature|Reg\.?|Registration)\b",
            body,
            maxsplit=1,
            flags=re.IGNORECASE,
        )[0].strip()

        # ----------------------------------------------------
        # Extract quantity, dosage, frequency
        # ----------------------------------------------------

        row_data = extract_row_data(
            body
        )

        if not row_data:
            continue

        medicines.append(
            {
                "medicine_name": normalize_medicine_name(
                    full_medicine_name
                ),
                "quantity": row_data[
                    "quantity"
                ],
                "dosage": row_data[
                    "dosage"
                ],
                "frequency": row_data[
                    "frequency"
                ],
            }
        )

    return medicines


# ============================================================
# REMOVE DUPLICATES
# ============================================================

def remove_duplicate_medicines(medicines):
    """Remove identical extracted medicine rows."""

    unique = []
    seen = set()

    for medicine in medicines:

        key = (
            medicine[
                "medicine_name"
            ].lower(),
            medicine[
                "quantity"
            ],
            medicine[
                "dosage"
            ].lower(),
            medicine[
                "frequency"
            ].lower(),
        )

        if key not in seen:

            seen.add(key)
            unique.append(
                medicine
            )

    return unique


# ============================================================
# VALIDATE MEDICINES
# ============================================================

def validate_medicines(medicines):
    """Final validation before returning extraction results."""

    valid = []

    for medicine in medicines:

        name = medicine.get(
            "medicine_name"
        )

        quantity = medicine.get(
            "quantity"
        )

        dosage = medicine.get(
            "dosage"
        )

        frequency = medicine.get(
            "frequency"
        )

        if not name:
            continue

        if (
            not isinstance(
                quantity,
                int,
            )
            or quantity <= 0
        ):
            continue

        if not dosage:
            continue

        if not frequency:
            continue

        # Do not accept a medicine name that
        # accidentally contains table column labels.
        if re.search(
            r"\b(?:Medicine|Quantity|Dosage|Frequency)\b",
            name,
            re.IGNORECASE,
        ):
            continue

        valid.append(
            medicine
        )

    return valid


# ============================================================
# MAIN PRESCRIPTION AGENT
# ============================================================

def prescription_agent(image_path):
    """
    Main Prescription Agent.

    Workflow:

        Image
          ↓
        EasyOCR
          ↓
        OCR cleaning
          ↓
        Standard table detection
          ↓
        Dynamic medicine extraction
          ↓
        Validation
          ↓
        EXTRACTED / NEEDS_REVIEW
    """

    try:

        # ----------------------------------------------------
        # OCR
        # ----------------------------------------------------

        results = reader.readtext(
            image_path
        )

        ocr_text = " ".join(
            result[1]
            for result in results
        )

        ocr_text = clean_ocr_text(
            ocr_text
        )

        print("\n--- OCR TEXT ---")
        print(ocr_text)

        # ----------------------------------------------------
        # STANDARD FORMAT ONLY
        # ----------------------------------------------------

        medicines = parse_dynamic_table(
            ocr_text
        )

        # ----------------------------------------------------
        # Remove duplicates
        # ----------------------------------------------------

        medicines = remove_duplicate_medicines(
            medicines
        )

        # ----------------------------------------------------
        # Validate
        # ----------------------------------------------------

        medicines = validate_medicines(
            medicines
        )

        # ----------------------------------------------------
        # Safety check
        #
        # If the supported table has multiple
        # strength rows but not every row could
        # be extracted, do NOT silently return
        # incomplete medical information.
        # ----------------------------------------------------

        strength_count = len(
            find_strengths(
                ocr_text
            )
        )

        if (
            strength_count > 0
            and len(medicines)
            != strength_count
        ):

            return {
                "status": "NEEDS_REVIEW",
                "message": (
                    "Prescription was detected, "
                    "but some medicine information "
                    "could not be reliably extracted."
                ),
                "medicines": medicines,
            }

        # ----------------------------------------------------
        # Final result
        # ----------------------------------------------------

        if not medicines:

            return {
                "status": "NEEDS_REVIEW",
                "message": (
                    "Prescription does not match "
                    "the supported MediCare+ standardized "
                    "format or medicine information "
                    "could not be reliably extracted."
                ),
                "medicines": [],
            }

        return {
            "status": "EXTRACTED",
            "message": (
                "Prescription information extracted "
                "successfully."
            ),
            "medicines": medicines,
        }

    except Exception as e:

        return {
            "status": "NEEDS_REVIEW",
            "message": (
                f"Prescription processing failed: {str(e)}"
            ),
            "medicines": [],
        }


# ============================================================
# DIRECT TEST
# ============================================================

if __name__ == "__main__":

    image_path = "uploads/p1.png"

    result = prescription_agent(
        image_path
    )

    print("\nFinal status:")
    print(
        result.get("status")
    )

    print("\nMessage:")
    print(
        result.get("message")
    )

    print("\nMedicines extracted:")

    for medicine in result.get(
        "medicines",
        []
    ):

        print(
            f"{medicine['medicine_name']} | "
            f"Quantity: {medicine['quantity']} | "
            f"Dosage: {medicine['dosage']} | "
            f"Frequency: {medicine['frequency']}"
        )