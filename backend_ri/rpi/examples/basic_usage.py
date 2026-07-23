"""
Basic Usage Example for RPI Engine.
"""

import json
from rpi import ResumeParser

def run_example():
    parser = ResumeParser()
    # Replace path with actual test resume path
    resume_json = parser.parse("../../test data/resume.pdf")
    print(json.dumps(resume_json, indent=2))

if __name__ == "__main__":
    run_example()
