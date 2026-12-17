from app.services.change_detector import detect_changes

old_manual = """
IT Support Policy

Employees must contact IT by email for technical support.

Password changes must be requested every 90 days.
"""

new_manual = """
IT Support Policy

Employees must submit a ticket through the IT support portal for technical support.

Password changes must be requested every 60 days.

All employees must enable multi-factor authentication.
"""

result = detect_changes(old_manual, new_manual)

print("CHANGE SUMMARY")
print(result["summary"])

print("\nDETECTED CHANGES")

for change in result["changes"]:
    print("\nType:", change["type"])
    print("Previous:", change["old_text"])
    print("Updated:", change["new_text"])
