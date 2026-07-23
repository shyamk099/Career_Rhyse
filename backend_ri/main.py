"""
Main Execution Script for backend_ri (Phase 5.1 Contact Intelligence Engine & RPI Output Architecture).
"""

import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from rpi import ResumeParser
from rpi.utils import FileDetector, rpi_logger
from rpi.models.resume_document import ResumeDocument

def main():
    rpi_logger.info("==================================================")
    rpi_logger.info("Starting RPI Engine - Phase 5.1 Contact Intelligence")
    rpi_logger.info("==================================================")

    if len(sys.argv) > 1:
        target_file = os.path.abspath(sys.argv[1])
        if not os.path.exists(target_file):
            rpi_logger.error(f"Provided file path does not exist: {target_file}")
            sys.exit(1)
        rpi_logger.info(f"Using command-line provided file: {target_file}")
    else:
        possible_test_dirs = [
            os.path.join(current_dir, "..", "test data"),
            os.path.join(current_dir, "..", "test_data"),
            os.path.join(current_dir, "test data"),
        ]
        
        test_data_dir = None
        for candidate_dir in possible_test_dirs:
            if os.path.exists(candidate_dir):
                test_data_dir = os.path.abspath(candidate_dir)
                break
                
        if not test_data_dir:
            rpi_logger.error("Could not locate test data folder!")
            sys.exit(1)

        rpi_logger.info(f"Located Test Data Directory: {test_data_dir}")

        target_file = FileDetector.find_first_supported_file(test_data_dir)
        if not target_file:
            rpi_logger.error(f"No supported resume file (.pdf, .docx, .txt) found in {test_data_dir}")
            sys.exit(1)

        rpi_logger.info(f"Detected Target Resume File: {target_file}")

    rpi_logger.info("Executing Pipeline & Phase 5.1 Contact Intelligence Engine...")
    from rpi.main import parse_and_save
    res_dict = parse_and_save(target_file)

    file_name = os.path.basename(target_file)
    output_dir = os.path.abspath(os.path.join(current_dir, "output", "rpi"))
    phases_dir = os.path.join(output_dir, "phases")

    ci = res_dict.get("contact_intelligence", {})
    name = ci.get("full_name", {}).get("value") if ci.get("full_name") else "N/A"
    emails = [e["value"] for e in ci.get("emails", [])]
    phones = [p["value"] for p in ci.get("phones", [])]

    print("\n---------------------------------")
    print(f"File                : {file_name}")
    print(f"Candidate Name      : {name}")
    print(f"Extracted Emails    : {emails}")
    print(f"Extracted Phones    : {phones}")
    print(f"Master Output       : {os.path.join(output_dir, 'final_resume.json')}")
    print(f"Phase Output Dir    : {phases_dir}")
    print(f"Phase 05 JSON       : {os.path.join(phases_dir, 'phase_05.json')}")
    print("---------------------------------\n")

if __name__ == "__main__":
    main()
