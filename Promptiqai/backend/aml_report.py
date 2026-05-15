import os
import sys
import json

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.audit import _get_engine, text

def generate_aml_report():
    """Generates a JSON report of all AML-related queries from the audit log."""
    print("Generating AML compliance query report...")
    try:
        engine = _get_engine()
        with engine.connect() as conn:
            result = conn.execute(text("SELECT u.email, a.query, a.timestamp FROM audit_log a JOIN users u ON a.user_id = u.id WHERE a.query ILIKE '%AML%' OR a.query ILIKE '%compliance%' ORDER BY a.timestamp DESC"))
            
            report = []
            for row in result:
                report.append({
                    'user_email': row[0],
                    'query': row[1],
                    'timestamp': str(row[2])
                })
            
            with open('aml_compliance_report.json', 'w') as f:
                json.dump(report, f, indent=4)
                
            print(f"Successfully generated aml_compliance_report.json with {len(report)} entries.")
    except Exception as e:
        print(f"Error generating report: {e}")

if __name__ == '__main__':
    generate_aml_report()
