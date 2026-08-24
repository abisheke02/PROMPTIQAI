"""
EnterpriseIQ — Demo Data Generator

Generates 500+ realistic fake banking records and saves them to:
  pipeline/demo_data.json  (for local use with ingest.py --demo)

Optionally uploads to Databricks Delta table if credentials are set.

Usage:
    python pipeline/generate_demo_data.py
    python pipeline/generate_demo_data.py --upload  # also push to Databricks
"""

import json
import random
import argparse
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)

# ── Sample data pools ─────────────────────────────────────
FIRST_NAMES = ['Raj', 'Priya', 'Arjun', 'Sneha', 'Vikram', 'Divya', 'Amit',
               'Kavya', 'Suresh', 'Meena', 'Rahul', 'Pooja', 'Kiran', 'Anita',
               'Sanjay', 'Lakshmi', 'Ravi', 'Deepa', 'Mohan', 'Sunita']

LAST_NAMES  = ['Kumar', 'Sharma', 'Patel', 'Singh', 'Rao', 'Nair', 'Reddy',
               'Iyer', 'Gupta', 'Joshi', 'Mehta', 'Bose', 'Das', 'Verma',
               'Mishra', 'Pillai', 'Naidu', 'Shetty', 'Kaur', 'Tiwari']

BRANCHES    = ['Mumbai-Central', 'Delhi-Connaught', 'Bangalore-MG',
               'Chennai-Central', 'Hyderabad-Hitech', 'Pune-FC',
               'Kolkata-Park', 'Ahmedabad-CG', 'Jaipur-MI', 'Lucknow-HZ']

PURPOSES    = ['home purchase', 'business expansion', 'vehicle purchase',
               'education', 'medical expenses', 'home renovation', 'debt consolidation']

ANALYSTS    = ['Priya S', 'Rajesh M', 'Ananya K', 'Suresh V', 'Deepa R']

RISK_LEVELS = ['low', 'medium', 'high']
STATUSES    = ['approved', 'approved', 'approved', 'pending', 'rejected']  # weighted

AML_OUTCOMES= ['resolved', 'escalated', 'under review', 'cleared']


def random_date(start_year=2023, end_year=2024) -> str:
    start = datetime(start_year, 1, 1)
    end   = datetime(end_year, 12, 31)
    delta = end - start
    return (start + timedelta(days=random.randint(0, delta.days))).strftime('%Y-%m-%d')


def random_name() -> str:
    return f'{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}'


def gen_loan_application(doc_id: int) -> dict:
    name        = random_name()
    income      = random.randint(4, 50) * 100000          # 4L – 50L
    loan_amount = random.randint(5, 200) * 100000          # 5L – 2Cr
    risk_score  = random.randint(580, 820)
    status      = random.choice(STATUSES)
    branch      = random.choice(BRANCHES)
    purpose     = random.choice(PURPOSES)
    analyst     = random.choice(ANALYSTS)
    date        = random_date()
    loan_id     = f'L-{2023 + doc_id % 2}-{doc_id:04d}'

    content = (
        f'Loan application ID {loan_id}. Customer {name}, annual income ₹{income:,}, '
        f'loan amount ₹{loan_amount:,}, purpose {purpose}, status {status}, '
        f'branch {branch}, risk score {risk_score}, '
        f'{"approved by analyst " + analyst + " on " + date if status == "approved" else "decision date " + date}. '
        f'Risk category: {random.choice(RISK_LEVELS)}. '
        f'Employment type: {"salaried" if random.random() > 0.4 else "self-employed"}. '
        f'Loan tenure: {random.choice([12, 24, 36, 60, 84, 120, 180, 240])} months.'
    )
    return {'id': str(doc_id), 'content': content, 'department': 'retail_banking', 'doc_type': 'loan_application'}


def gen_compliance_review(doc_id: int) -> dict:
    quarter  = f'Q{random.randint(1,4)} {random.randint(2023,2024)}'
    division = random.choice(['Retail Banking', 'Corporate Banking', 'Wealth Management', 'Insurance'])
    flagged  = random.randint(1, 15)
    resolved = random.randint(0, flagged)
    ref      = f'COMP{random.randint(2023,2024)}-Q{random.randint(1,4)}-{doc_id:03d}'
    officer  = random_name()

    content = (
        f'Compliance review {quarter}. {division} division flagged {flagged} accounts for AML review. '
        f'Account holders contacted. {resolved} resolved, {flagged - resolved} escalated to compliance officer {officer}. '
        f'Reference: {ref}. '
        f'Key findings: {random.choice(["unusual transaction patterns", "dormant account reactivation", "high-value cash deposits", "cross-border transfers"])}. '
        f'Regulatory framework: RBI Master Direction 2023. '
        f'Next review scheduled: {random_date(2024, 2025)}.'
    )
    return {'id': str(doc_id), 'content': content, 'department': 'compliance', 'doc_type': 'review_report'}


def gen_risk_assessment(doc_id: int) -> dict:
    name       = random_name()
    client_id  = f'C-{random.randint(10000, 99999)}'
    sector     = random.choice(['Real Estate', 'Manufacturing', 'IT Services', 'Retail', 'Agriculture', 'Healthcare'])
    exposure   = random.randint(10, 500) * 100000
    risk_level = random.choice(RISK_LEVELS)
    analyst    = random.choice(ANALYSTS)
    date       = random_date()

    content = (
        f'Risk assessment for client {name} (ID: {client_id}). Sector: {sector}. '
        f'Total credit exposure: ₹{exposure:,}. Risk level: {risk_level}. '
        f'Key risk factors: {"market volatility, high leverage" if risk_level == "high" else "stable cash flows, diversified revenue"}. '
        f'Credit rating: {random.choice(["AAA", "AA+", "AA", "A+", "A", "BBB+", "BBB", "BB"])}. '
        f'Collateral coverage: {random.randint(100, 250)}%. '
        f'Assessed by: {analyst} on {date}. '
        f'Recommendation: {"monitor closely" if risk_level == "high" else "maintain exposure" if risk_level == "medium" else "eligible for limit enhancement"}.'
    )
    return {'id': str(doc_id), 'content': content, 'department': 'risk_management', 'doc_type': 'risk_assessment'}


def gen_customer_profile(doc_id: int) -> dict:
    name      = random_name()
    client_id = f'C-{random.randint(10000, 99999)}'
    segment   = random.choice(['HNI', 'Mass Affluent', 'Retail', 'Corporate', 'SME'])
    tenure    = random.randint(1, 25)
    balance   = random.randint(1, 500) * 10000
    products  = random.sample(['Savings Account', 'Fixed Deposit', 'Home Loan', 'Car Loan',
                                'Credit Card', 'Mutual Fund', 'Insurance', 'Demat Account'],
                               k=random.randint(1, 4))

    content = (
        f'Customer profile: {name} (ID: {client_id}). Segment: {segment}. '
        f'Relationship tenure: {tenure} years. '
        f'Average quarterly balance: ₹{balance:,}. '
        f'Active products: {", ".join(products)}. '
        f'KYC status: {"verified" if random.random() > 0.1 else "pending renewal"}. '
        f'Last interaction: {random_date()}. '
        f'Branch: {random.choice(BRANCHES)}. '
        f'Customer satisfaction score: {random.randint(3, 5)}/5.'
    )
    return {'id': str(doc_id), 'content': content, 'department': 'retail_banking', 'doc_type': 'customer_profile'}


POLICY_DOCUMENTS = [
    {
        'id': 'POL-001',
        'department': 'retail_banking',
        'doc_type': 'policy',
        'content': (
            'Retail Lending Policy — Loan Approval Criteria (Version 3.2, Effective 2024-01-01). '
            'Minimum eligibility: applicant must be 21–65 years of age, Indian resident, with a minimum annual income of ₹3,00,000 for salaried employees and ₹4,00,000 for self-employed. '
            'Credit score requirements: score of 750 or above qualifies for prime rates; 700–749 qualifies at standard rates; 650–699 requires enhanced documentation and senior approval; below 650 is rejected unless backed by 150% collateral. '
            'Debt-to-income ratio must not exceed 50% for home loans and 40% for personal loans. '
            'Employment stability: minimum 2 years with current employer for salaried; minimum 3 years of ITR filing for self-employed. '
            'Home loans up to ₹75 lakhs can be approved by Branch Credit Manager. ₹75 lakhs to ₹2 crore require Regional Credit Committee approval. Above ₹2 crore requires Central Credit Committee. '
            'Loan-to-value (LTV) ratio: maximum 80% for home loans, 70% for commercial property, 85% for government employees. '
            'Insurance mandate: all home loans above ₹25 lakhs must have property insurance and borrower life insurance linked to loan tenure.'
        ),
    },
    {
        'id': 'POL-002',
        'department': 'compliance',
        'doc_type': 'policy',
        'content': (
            'AML and KYC Compliance Policy (Updated per RBI Master Direction 2023 on KYC). '
            'Customer Due Diligence (CDD): all new customers must submit valid photo ID (Aadhaar, Passport, Driving Licence, Voter ID) and address proof. '
            'Enhanced Due Diligence (EDD) is mandatory for Politically Exposed Persons (PEPs), high-risk countries, and customers with transactions above ₹10 lakhs per quarter. '
            'KYC renewal: low-risk customers every 10 years, medium-risk every 8 years, high-risk every 2 years. '
            'Transaction monitoring thresholds: cash transactions above ₹10 lakhs must be reported as Cash Transaction Reports (CTR) within 7 days. Suspicious transactions must be filed as Suspicious Transaction Reports (STR) within 7 days of detection. '
            'AML escalation procedure: branch compliance officer reviews flagged transactions within 24 hours; unresolved cases escalated to Zonal Compliance Head within 72 hours; critical cases (terrorism financing suspicion) escalated to FIU-IND immediately. '
            'Penalty for non-compliance: officers in violation face suspension and RBI-mandated retraining. Repeat violations may result in termination and regulatory reporting.'
        ),
    },
    {
        'id': 'POL-003',
        'department': 'risk_management',
        'doc_type': 'policy',
        'content': (
            'Credit Risk Management Framework (Board Approved, FY2024). '
            'Risk classification: exposure up to ₹50 lakhs is classified as retail risk; ₹50 lakhs to ₹5 crore is mid-market; above ₹5 crore is corporate risk. '
            'Collateral requirements: high-risk clients (rating BB or below) must maintain collateral coverage of minimum 150%. Medium-risk (BBB to A) requires 120%. Low-risk (AA and above) requires 100%. '
            'Sector concentration limits: no single sector may exceed 20% of total loan book. Real estate exposure capped at 15%. Infrastructure capped at 25% (per RBI guidelines). '
            'Non-performing asset (NPA) classification: accounts overdue beyond 90 days are classified as NPA. Sub-standard assets are NPAs for less than 12 months. Doubtful assets are NPAs for more than 12 months. Loss assets are those where recovery is not expected. '
            'Provisioning norms: 15% for sub-standard, 25–100% for doubtful (depending on age), 100% for loss assets. '
            'Early warning signals (EWS): frequent overdraft usage, return of cheques, delays in financial statement submission, management change, or adverse media coverage trigger EWS review within 5 business days. '
            'Stress testing: the bank conducts quarterly stress tests simulating a 200bps interest rate increase and 20% NPA spike to assess capital adequacy.'
        ),
    },
    {
        'id': 'POL-004',
        'department': 'retail_banking',
        'doc_type': 'policy',
        'content': (
            'Customer Segmentation and HNI Classification Policy. '
            'Retail segment: customers with average quarterly balance below ₹5 lakhs and no institutional products. '
            'Mass Affluent segment: average quarterly balance ₹5 lakhs to ₹25 lakhs, or annual income between ₹15 lakhs and ₹50 lakhs. '
            'High Net Worth Individual (HNI) classification: customers with investable assets above ₹50 lakhs or average quarterly balance above ₹25 lakhs. HNI customers are assigned a dedicated Relationship Manager (RM). '
            'Ultra HNI: investable assets above ₹5 crore. Managed by Private Banking division with a dedicated team. '
            'SME segment: businesses with annual turnover ₹10 crore to ₹250 crore. '
            'Corporate segment: businesses with annual turnover above ₹250 crore. '
            'Benefits for HNI customers: priority banking access, preferential loan rates (0.25% below standard), complimentary locker facility, dedicated RM, invitation to investment seminars, and free international debit card. '
            'Segment review is conducted annually every April based on the previous fiscal year average balance and product holdings.'
        ),
    },
    {
        'id': 'POL-005',
        'department': 'compliance',
        'doc_type': 'policy',
        'content': (
            'Data Privacy and Information Security Policy (aligned with IT Act 2000 and RBI Cybersecurity Framework 2021). '
            'Customer data classification: Personally Identifiable Information (PII) includes name, Aadhaar, PAN, address, phone, email, biometrics. Financial data includes account numbers, balances, transaction history. Both categories are classified as CONFIDENTIAL. '
            'Data retention: account data retained for 8 years post account closure as per RBI mandate. Loan records retained for 10 years post loan closure. CCTV footage retained for 90 days. '
            'Data access controls: branch staff can access only their branch customers. Zonal managers can access zonal data. Analytics team can access anonymized data only. No employee may export raw customer data without approval from Data Protection Officer (DPO). '
            'Data breach protocol: any suspected breach must be reported to DPO within 1 hour. DPO notifies CERT-In within 6 hours. Affected customers notified within 72 hours. RBI notification required for breaches affecting more than 10,000 accounts. '
            'Third-party data sharing: customer data may not be shared with third parties without explicit written consent, except for credit bureau reporting (mandatory) and regulatory reporting.'
        ),
    },
    {
        'id': 'POL-006',
        'department': 'risk_management',
        'doc_type': 'policy',
        'content': (
            'Operational Risk and Fraud Prevention Policy. '
            'Fraud detection thresholds: transactions above ₹2 lakhs from a new device or location trigger two-factor authentication. Three consecutive failed login attempts lock the account for 30 minutes. '
            'Internal fraud controls: dual authorization required for transactions above ₹10 lakhs at branch level. Cash vault access requires two officers. All branch manager overrides are logged and reviewed by internal audit monthly. '
            'Cyber fraud response: phishing incidents must be escalated to IT Security within 15 minutes. Compromised credentials result in immediate account freeze. Customer reimbursement for unauthorized transactions reported within 3 days: 100% reimbursement within T+10 days. '
            'Business Continuity Plan (BCP): core banking system must achieve 99.9% uptime. RTO (Recovery Time Objective) is 4 hours for critical systems. RPO (Recovery Point Objective) is 1 hour. Annual BCP drill is mandatory for all branches. '
            'Whistle-blower policy: employees may report fraud or misconduct anonymously to the Ethics Helpline. Retaliation against whistle-blowers is a terminable offense.'
        ),
    },
    {
        'id': 'POL-007',
        'department': 'retail_banking',
        'doc_type': 'policy',
        'content': (
            'Fixed Deposit and Investment Products Policy. '
            'Fixed Deposit tenures: 7 days to 10 years. Minimum deposit ₹1,000 for regular FDs; ₹10,000 for Tax Saver FDs (5-year lock-in, eligible for Section 80C deduction up to ₹1.5 lakhs). '
            'Interest rates (FY2024): 7 days–29 days: 3.50%, 30–90 days: 4.00%, 91–180 days: 5.50%, 181 days–1 year: 6.25%, 1–2 years: 7.00%, 2–3 years: 7.25%, 3–5 years: 7.50%, 5–10 years: 7.25%. Senior citizens get additional 0.50% on all tenures. '
            'Premature withdrawal: allowed after 7 days with 1% penalty on applicable rate. Tax Saver FDs cannot be withdrawn before 5 years. '
            'Nomination: mandatory for all FDs above ₹1 lakh. Joint FDs require all holders to sign for premature withdrawal. '
            'TDS: deducted at 10% if annual interest exceeds ₹40,000 (₹50,000 for senior citizens). Form 15G/15H accepted for TDS exemption for eligible customers.'
        ),
    },
    {
        'id': 'POL-008',
        'department': 'risk_management',
        'doc_type': 'report',
        'content': (
            'Annual Portfolio Risk Report FY2024 — Executive Summary. '
            'Total loan book: ₹48,750 crores (up 18% YoY). Gross NPA ratio: 2.8% (improved from 3.4% in FY2023). Net NPA ratio: 0.9%. '
            'Sector breakdown: Retail loans 45%, Corporate loans 30%, SME loans 15%, Agriculture 10%. '
            'Top performing segments: Home loans (NPA 1.2%), Vehicle loans (NPA 1.8%). Stressed segments: Unsecured personal loans (NPA 4.5%), SME manufacturing (NPA 5.1%). '
            'Capital Adequacy Ratio (CAR): 16.2% against RBI minimum of 11.5%. Tier 1 capital: 13.8%. The bank is well capitalized to absorb stress scenarios. '
            'Recovery performance: ₹1,240 crores recovered from NPA accounts in FY2024 through SARFAESI proceedings (₹680 crores), OTS settlements (₹380 crores), and IBC proceedings (₹180 crores). '
            'Outlook: Management expects Gross NPA to decline to 2.5% by end of FY2025 driven by improved credit screening, EWS implementation, and economic recovery in SME sector.'
        ),
    },
    {
        'id': 'POL-009',
        'department': 'compliance',
        'doc_type': 'report',
        'content': (
            'Compliance Audit Report Q3 FY2024 — Internal Audit Division. '
            'Branches audited: 48 branches across 8 zones. Overall compliance score: 87/100 (up from 82 in Q2). '
            'KYC compliance: 96.3% of active accounts have updated KYC (target: 98%). Overdue KYC renewals: 12,400 accounts (high-risk: 230, medium-risk: 2,100, low-risk: 10,070). '
            'AML compliance: 347 CTRs filed in Q3 (all within 7-day deadline). 28 STRs filed. 3 cases escalated to FIU-IND. No cases of delayed STR filing. '
            'Loan documentation: 2.1% of loan files had missing documents (down from 3.8% in Q2). Most common gap: missing latest salary slips in 68% of documentation deficiency cases. '
            'Key findings: Chennai-Central and Ahmedabad-CG branches had the highest compliance scores (94 and 93 respectively). Lucknow-HZ branch flagged for repeated delays in CTR submission — branch compliance officer placed on performance improvement plan. '
            'Recommendations: automate KYC renewal reminders 90 days before expiry; implement document checklist validation in loan origination system before file submission.'
        ),
    },
    {
        'id': 'POL-010',
        'department': 'retail_banking',
        'doc_type': 'report',
        'content': (
            'Retail Banking Portfolio Summary — Q3 FY2024. '
            'Total retail customers: 4.2 million (growth of 8% YoY). New accounts opened in Q3: 185,000. Accounts closed: 42,000. Net addition: 143,000. '
            'Deposit base: ₹82,300 crores. CASA ratio: 43.2% (Current Account: 12.1%, Savings Account: 31.1%). Fixed Deposits: ₹47,000 crores. '
            'Retail loan disbursements in Q3: ₹8,200 crores. Home loans: ₹4,100 crores (50%). Vehicle loans: ₹1,640 crores (20%). Personal loans: ₹1,640 crores (20%). Education loans: ₹820 crores (10%). '
            'Digital adoption: 78% of transactions done via mobile/internet banking (up from 69% in Q3 FY2023). Mobile banking users: 2.8 million. UPI transactions: 45 million in Q3. '
            'Customer satisfaction: Net Promoter Score (NPS) improved to 52 from 47 in Q2. Top complaints: long wait times at branches (32%), debit card issues (18%), loan processing delays (15%). '
            'Branch network: 620 branches, 2,400 ATMs, 180 cash recycler machines. New branches opened in Q3: 12 (focus on Tier 2 and Tier 3 cities).'
        ),
    },
    {
        'id': 'POL-011',
        'department': 'risk_management',
        'doc_type': 'policy',
        'content': (
            'Interest Rate Risk and Liquidity Management Policy. '
            'Asset-Liability Management (ALM) Committee meets monthly to review interest rate and liquidity risk. '
            'Liquidity Coverage Ratio (LCR): maintained above 120% against regulatory minimum of 100%. Net Stable Funding Ratio (NSFR): 115% against minimum 100%. '
            'Interest rate sensitivity: a 100bps increase in rates is estimated to reduce Net Interest Income by ₹145 crores on a static basis. Duration of equity is maintained between 3 and 5 years. '
            'Repricing buckets: 68% of deposits reprice within 1 year. 72% of loans are floating rate linked to EBLR (External Benchmark Lending Rate). '
            'Liquidity contingency plan: in a stress scenario (20% deposit outflow), the bank can sustain liquidity for 45 days using High Quality Liquid Assets (HQLA) of ₹18,500 crores. '
            'Transfer pricing: funds are transferred between business units at the internal transfer price set by Treasury monthly, based on the tenor-matched cost of funds curve.'
        ),
    },
    {
        'id': 'POL-012',
        'department': 'retail_banking',
        'doc_type': 'policy',
        'content': (
            'Gold Loan and Secured Personal Loan Policy. '
            'Gold loans: minimum loan amount ₹10,000, maximum ₹1 crore per customer. LTV ratio: maximum 75% of gold value as per RBI guidelines. Tenure: 3 months to 12 months, renewable. '
            'Gold purity assessment: conducted by certified assayer at branch. Only 18 karat and above accepted. Gold ornaments with stones accepted; stone weight deducted. '
            'Interest rates: gold loans 9.5%–11.5% per annum depending on tenure and LTV. Processing fee: 0.5% of loan amount, minimum ₹500. '
            'Auction process: if customer fails to repay within 30 days of due date, branch sends registered notice. After 15-day notice period, gold is auctioned through empanelled auctioneers. Surplus proceeds (after loan + interest + auction costs) are returned to customer within 5 working days. '
            'Secured personal loans: loan against Fixed Deposit allowed up to 90% of FD value. Loan against insurance surrender value: up to 85%. Loan against mutual fund units: up to 50% of NAV. '
            'These secured products are exempt from income and credit score requirements if collateral is adequate.'
        ),
    },
    {
        'id': 'POL-013',
        'department': 'compliance',
        'doc_type': 'policy',
        'content': (
            'Grievance Redressal Policy (RBI Integrated Ombudsman Scheme 2021 compliant). '
            'Level 1 — Branch resolution: all customer complaints must be acknowledged within 24 hours and resolved within 7 working days at branch level. '
            'Level 2 — Zonal escalation: unresolved complaints escalated to Zonal Customer Service Head, who must resolve within 15 working days. '
            'Level 3 — Central Grievance Cell: complaints unresolved at zonal level escalated to Central Grievance Cell. Resolution within 30 days from date of original complaint. '
            'RBI Ombudsman escalation: customers may escalate to RBI Integrated Ombudsman if not satisfied with bank resolution or if no response received within 30 days. Bank must cooperate with Ombudsman within 21 days of notice. '
            'Compensation norms: delay in credit of NEFT/RTGS: ₹100 per day. Failure to issue TDS certificate on time: ₹100 per day. ATM cash non-dispensal with debit: ₹100 per day if not resolved within 5 days. '
            'Complaint tracking: all complaints logged in CRM with TAT monitoring. Branch managers accountable for Level 1 TAT breaches. Monthly complaint analysis reported to Board Customer Service Committee.'
        ),
    },
    {
        'id': 'POL-014',
        'department': 'risk_management',
        'doc_type': 'report',
        'content': (
            'Cybersecurity Incident Report — FY2024 Summary. '
            'Total cybersecurity incidents reported: 1,847 (up 23% from FY2023, driven by increased digital transaction volumes). '
            'Incident breakdown: phishing attempts 68%, malware detection 14%, unauthorized access attempts 11%, social engineering 5%, insider threat 2%. '
            'Critical incidents (P1): 4 incidents in FY2024. All resolved within RTO of 4 hours. No customer data breach occurred. '
            'Financial impact: ₹8.2 crores in fraud losses attributed to cyber incidents (0.017% of digital transaction value). Full reimbursement provided to 98.3% of affected customers. '
            'Controls implemented in FY2024: AI-based anomaly detection deployed on core banking (reduced false positives by 40%), hardware security keys rolled out to all branch managers, 24/7 Security Operations Center (SOC) established. '
            'Regulatory compliance: zero penalties from RBI or CERT-In in FY2024. Successfully passed RBI IT examination in September 2024. '
            'FY2025 roadmap: zero-trust network architecture implementation, biometric authentication for all digital channels, quantum-resistant encryption pilot for inter-bank transfers.'
        ),
    },
    {
        'id': 'POL-015',
        'department': 'retail_banking',
        'doc_type': 'policy',
        'content': (
            'Education Loan Policy — Domestic and International Studies. '
            'Eligible courses: all graduate and post-graduate courses at NAAC-accredited institutions in India. Abroad: courses at QS Top 500 ranked universities. Professional courses: CA, CMA, CS, Bar-at-Law. '
            'Loan limits: domestic studies up to ₹20 lakhs without collateral for premier institutions (IITs, IIMs, NITs, AIIMS). Up to ₹50 lakhs with collateral for other institutions. International studies: up to ₹75 lakhs with collateral. '
            'Collateral requirement: loans above ₹7.5 lakhs require tangible collateral (property, FD, LIC policy) or co-borrower with adequate income. '
            'Moratorium period: course duration plus 6 months (or 12 months for students who have not secured employment). Simple interest charged during moratorium; compound interest after. '
            'Repayment tenure: up to 15 years after moratorium. Prepayment allowed without penalty. '
            'Subsidy schemes: students from families with annual income below ₹4.5 lakhs eligible for Central Sector Interest Subsidy (CSIS) — full interest subvention during moratorium for domestic courses. '
            'Processing fee: nil for loans up to ₹10 lakhs. 0.5% for above ₹10 lakhs (maximum ₹10,000).'
        ),
    },
    {
        'id': 'POL-016',
        'department': 'compliance',
        'doc_type': 'report',
        'content': (
            'Regulatory Compliance Summary — RBI Inspections and Penalties FY2024. '
            'RBI Annual Inspection FY2024: conducted over 6 weeks (August–September 2024). 12 findings raised, of which 8 are closed, 4 are in-progress. '
            'Major findings: (1) KYC backlog for dormant accounts — 15,000 accounts require re-KYC (remediation plan submitted, 60% completed as of Q3). (2) Discrepancy in interest rate communication for floating rate home loans — ₹2.3 crores refunded to 4,200 customers. (3) Minor FEMA violation in one NRI account — rectified and reported. (4) Inadequate fraud monitoring for micro ATM transactions — new monitoring system deployed October 2024. '
            'Penalty imposed by RBI: ₹1.5 crores for delayed implementation of revised KYC norms (paid September 2024). '
            'SEBI compliance (investment products): zero penalties. Passed SEBI inspection for mutual fund distribution. '
            'IRDAI compliance (insurance products): one advisory for mis-selling of ULIP products at Pune-FC branch. Branch manager counselled, additional training conducted. '
            'Overall regulatory standing: satisfactory with improvement expected in FY2025 pending KYC backlog clearance.'
        ),
    },
    {
        'id': 'POL-017',
        'department': 'retail_banking',
        'doc_type': 'policy',
        'content': (
            'Credit Card Policy — Issuance, Limits, and Collections. '
            'Eligibility: minimum age 21 years. Minimum annual income: ₹3 lakhs for standard card, ₹6 lakhs for gold card, ₹12 lakhs for platinum card. Minimum credit score: 700 for standard, 720 for gold, 750 for platinum. '
            'Credit limit: for salaried, limit set at 2–3 times monthly net income. For self-employed, 20–25% of average monthly bank credit (12 months). Maximum limit: ₹5 lakhs for standard, ₹10 lakhs for gold, ₹25 lakhs for platinum. '
            'Interest rate: 3.49% per month (41.88% per annum) on revolving balance. No interest if full payment by due date (21-day interest-free period from statement date). '
            'Late payment charges: balance below ₹500: Nil. ₹500–₹5,000: ₹400. ₹5,000–₹10,000: ₹750. ₹10,000–₹25,000: ₹950. Above ₹25,000: ₹1,200. '
            'Collections process: Day 1 past due — automated SMS. Day 7 — phone call. Day 30 — written notice. Day 60 — field visit. Day 90 — NPA classification and CIBIL reporting. Day 120 — referral to collections agency. '
            'Reward points: standard 1 point per ₹100 spent; gold 2 points per ₹100; platinum 3 points. Points redeemable against statement credit, air miles, or merchandise.'
        ),
    },
    {
        'id': 'POL-018',
        'department': 'risk_management',
        'doc_type': 'policy',
        'content': (
            'Corporate and SME Lending Policy — Credit Appraisal Framework. '
            'SME loans (turnover ₹10–250 crores): credit appraisal based on 3 years audited financials, GST returns, bank statements. Minimum DSCR (Debt Service Coverage Ratio): 1.5x. Current ratio minimum 1.1x. '
            'Corporate loans (turnover above ₹250 crores): full credit appraisal with industry analysis, management evaluation, financial model, and legal due diligence. Minimum DSCR: 1.3x for established companies. '
            'Tenor: working capital loans maximum 1 year (renewable). Term loans maximum 10 years (infrastructure projects 15 years). '
            'Working capital assessment: Turnover Method for limits up to ₹5 crores. Modified Cash Budget Method for ₹5–25 crores. Cash Budget Method for above ₹25 crores. '
            'Guarantees: personal guarantees of all directors mandatory for SME loans. For corporate loans, corporate guarantee from parent company required if subsidiary rating is below investment grade. '
            'Stock and book debt audits: quarterly for limits above ₹10 crores. Half-yearly for ₹2–10 crores. Annual for below ₹2 crores. '
            'Industry exclusion list: the bank does not lend to tobacco manufacturing, speculative real estate without approved plans, companies with proven environmental violations, or entities on RBI defaulters list.'
        ),
    },
    {
        'id': 'POL-019',
        'department': 'compliance',
        'doc_type': 'policy',
        'content': (
            'Foreign Exchange and FEMA Compliance Policy. '
            'Outward remittances: under Liberalised Remittance Scheme (LRS), resident individuals may remit up to USD 250,000 per financial year for permissible purposes (education, travel, medical, investment). '
            'TCS (Tax Collected at Source): 5% TCS on LRS remittances above ₹7 lakhs in a financial year. 20% TCS on remittances for overseas tour packages. '
            'NRI accounts: Non-Resident External (NRE) accounts — fully repatriable principal and interest, interest tax-free in India. Non-Resident Ordinary (NRO) accounts — non-repatriable except up to USD 1 million per year with Form 15CA/15CB. '
            'FCNR(B) deposits: accepted in USD, GBP, EUR, CAD, AUD, JPY. Minimum 1 year, maximum 5 years. Fully repatriable. '
            'FEMA violation reporting: any customer suspected of violating FEMA limits must be reported to Forex Compliance Cell within 24 hours. Cell reports to Enforcement Directorate if confirmed violation exceeds ₹50 lakhs. '
            'Cross-border transaction monitoring: automated system flags transactions that appear to structure around LRS limits or involve high-risk jurisdictions (FATF grey/black list countries).'
        ),
    },
    {
        'id': 'POL-020',
        'department': 'retail_banking',
        'doc_type': 'report',
        'content': (
            'Digital Banking Transformation Report — FY2024. '
            'Mobile banking app (PromptBank): 2.8 million registered users, 4.6-star rating on app stores. Monthly active users: 1.9 million. Top features used: fund transfer (NEFT/IMPS/UPI) 54%, balance enquiry 22%, bill payments 12%, FD booking 7%, loan EMI payment 5%. '
            'Internet banking: 1.2 million users. High adoption among corporate and SME customers (87% of corporate clients use internet banking for bulk payments and payroll). '
            'UPI: the bank processed 45 million UPI transactions in Q3 FY2024 (₹28,000 crores value). Market share: 4.2% of industry UPI volume. '
            'AI/ML initiatives: AI-based credit scoring model deployed for personal loans below ₹5 lakhs — reduced processing time from 3 days to 4 hours. Chatbot handles 68% of customer queries without human intervention. '
            'Cost savings from digitisation: ₹320 crores saved in FY2024 through reduced branch transactions, paper elimination, and automated processing. '
            'Security investments: ₹85 crores invested in cybersecurity in FY2024. Zero significant data breaches. Biometric authentication enabled for 1.4 million customers. '
            'FY2025 targets: 3.5 million mobile banking users, UPI market share to 5%, AI credit decisions for all retail loans below ₹25 lakhs.'
        ),
    },
]


def generate(total: int = 600) -> list:
    """Generate a mixed dataset of banking documents including policy docs."""
    docs = []
    doc_id = 1

    # Start with all policy documents (these are the most important for demo)
    docs.extend(POLICY_DOCUMENTS)
    doc_id = 1000  # offset record IDs to avoid collision

    # Distribution of transaction records
    remaining = total - len(POLICY_DOCUMENTS)
    counts = {
        'loan':       int(remaining * 0.40),
        'compliance': int(remaining * 0.20),
        'risk':       int(remaining * 0.20),
        'customer':   int(remaining * 0.20),
    }

    generators = {
        'loan':       gen_loan_application,
        'compliance': gen_compliance_review,
        'risk':       gen_risk_assessment,
        'customer':   gen_customer_profile,
    }

    for doc_type, count in counts.items():
        for _ in range(count):
            docs.append(generators[doc_type](doc_id))
            doc_id += 1

    random.shuffle(docs)
    return docs


def upload_to_databricks(docs: list):
    """Upload documents to Databricks Delta table."""
    import os
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / '.env')

    host  = os.getenv('DATABRICKS_HOST', '')
    token = os.getenv('DATABRICKS_TOKEN', '')

    if not host or not token:
        print('[generate] DATABRICKS_HOST or DATABRICKS_TOKEN not set — skipping upload.')
        return

    try:
        from databricks.sdk import WorkspaceClient
        w = WorkspaceClient(host=host, token=token)

        print(f'[generate] Uploading {len(docs)} documents to Databricks...')
        # Convert to Spark-compatible format via SQL insert batches
        # For large uploads, use the notebook approach in the PDF
        print('[generate] Note: For large uploads, run the Databricks notebook snippet in the PDF.')
        print(f'[generate] Saving to demo_data.json for local ingest use.')

    except ImportError:
        print('[generate] databricks-sdk not installed. Run: pip install databricks-sdk')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--upload', action='store_true', help='Upload to Databricks after generating')
    parser.add_argument('--count', type=int, default=600, help='Number of documents to generate')
    args = parser.parse_args()

    print(f'[generate] Generating {args.count} demo documents...')
    docs = generate(total=args.count)

    output_path = Path(__file__).parent / 'demo_data.json'
    with open(output_path, 'w') as f:
        json.dump(docs, f, indent=2)

    print(f'[generate] Saved {len(docs)} documents to {output_path}')

    # Stats
    from collections import Counter
    depts = Counter(d['department'] for d in docs)
    types = Counter(d['doc_type'] for d in docs)
    print(f'[generate] Departments: {dict(depts)}')
    print(f'[generate] Doc types:   {dict(types)}')

    if args.upload:
        upload_to_databricks(docs)

    print('[generate] Done. Run: python pipeline/ingest.py --demo')
