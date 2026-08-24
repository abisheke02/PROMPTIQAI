# EnterpriseIQ — Investor Demo Script
**Duration:** 8–10 minutes | **URL:** http://localhost:3000

---

## THE PITCH (30 seconds before opening laptop)

> "Banks, law firms, and government agencies sit on massive amounts of private data —
> policies, audit reports, compliance documents. They can't send that data to OpenAI or any cloud AI.
> EnterpriseIQ lets them ask questions across all that data using a private LLM running inside their own firewall.
> Let me show you."

---

## STEP 1 — Login Page (1 min)

**Open:** http://localhost:3000

**Say:**
> "This is the login screen. Notice the left panel — Zero Data Egress, Private LLM, full Audit Trail.
> These are the things that matter to a CISO at a bank.
> The data comes from Databricks — their existing data platform. Nothing new to set up."

**Action:** Click `analyst@demo.com` credential (auto-fills), click **Sign In →**

---

## STEP 2 — Dashboard (2 min)

**Say:**
> "This is the dashboard. In real-time you can see:
> how many queries have been run, how many documents are indexed,
> and the infrastructure status — Elasticsearch, Llama3, Postgres, Databricks.
> Everything is green. Everything is private."

**Point to:**
- Stat cards — "10 queries today, 1304 chunks indexed from Databricks"
- Infrastructure panel — "Databricks: Connected. Llama3: Healthy."
- Architecture banner — "Databricks → Elasticsearch → Llama3 → EnterpriseIQ. Air-gapped."
- Recent Queries panel — "Every query is logged with the user and sources cited."

**Action:** Click **Open Chat →**

---

## STEP 3 — Chat, No Filter (2 min)

**Say:**
> "Let's ask a question across all departments."

**Type and ask:**
> `What is the minimum credit score required for loan approval?`

**While it streams:**
> "It's searching the vector index — 1304 chunks from Databricks —
> finding the most relevant policy documents, then running them through Llama3 locally.
> No internet call. No OpenAI. This is running on your GPU."

**After answer:**
> "Notice the sources — POL-001, retail_banking. It cited exactly where the answer came from.
> That's critical for regulated industries — every answer is auditable."

---

## STEP 4 — Department Filter (2 min)

**Say:**
> "Now here's where it gets interesting for enterprise.
> Different teams only need to search their own data.
> A compliance officer shouldn't have to sift through risk management documents."

**Action:** Click **Compliance** filter button (turns blue)

**Say:**
> "Now it will only search compliance documents."

**Type and ask:**
> `What is the AML escalation procedure for suspicious transactions?`

**After answer:**
> "Same engine — but now scoped to compliance data only.
> You can imagine each department having their own scoped access."

**Action:** Click **Risk Management** filter

**Ask:**
> `What are the collateral requirements for high-risk clients?`

---

## STEP 5 — Audit Log (2 min)

**Action:** Click **Audit Log** in header

**Say:**
> "Every single query is logged. User, timestamp, which documents were retrieved, department filter used.
> This is what a bank's compliance team needs.
> RBI requires audit trails for all AI-generated outputs — we have it built in."

**Action:** Click **⬇ Export CSV**

**Say:**
> "One click export for compliance reporting."

**Then say:**
> "Now watch this — sign out and log back in as the manager."

**Action:** Sign out → login as `manager@demo.com / demo123` → go to Audit Log

**Say:**
> "The manager sees every user's queries across the organisation.
> Role-based access control is built into the platform."

---

## STEP 6 — The Close (30 seconds)

**Say:**
> "What you just saw:
> - Private LLM on enterprise data — no cloud, no OpenAI
> - Connected to Databricks — their existing data platform
> - Department-level access control
> - Full audit trail, one-click export
>
> The use cases are banking, legal, government — anywhere data can't leave the building.
> We're targeting a $4B market where no good private solution exists today.
> We're looking for [X] to build the sales team and close our first 3 enterprise customers."

---

## BACKUP QUESTIONS (if asked to demo more)

| Question | Filter | What it shows |
|---|---|---|
| `How are HNI customers classified?` | Retail Banking | Customer segmentation |
| `What penalties did RBI impose in FY2024?` | Compliance | Regulatory reporting |
| `What is the bank's NPA ratio?` | Risk Management | Financial analytics |
| `What are the FD interest rates for senior citizens?` | Retail Banking | Product knowledge |
| `What is the data breach notification timeline?` | Compliance | Data privacy policy |

---

## IF ASKED TECHNICAL QUESTIONS

| Question | Answer |
|---|---|
| "What LLM?" | Llama3 8B, running via Ollama, fully local |
| "Where's the data?" | Databricks Delta table → embedded with nomic-embed-text → Elasticsearch KNN |
| "How is it private?" | All containers run inside Docker on-premise. Zero outbound calls during query |
| "Can it connect to our data?" | Yes — point ingest.py at any Databricks table, re-run ingestion |
| "What about hallucinations?" | Answers are strictly grounded in retrieved documents. If not in the docs, it says so |
| "Scale?" | Elasticsearch scales to billions of vectors. Llama3 can be swapped for larger models |
