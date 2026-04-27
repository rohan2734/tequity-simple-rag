[
  {
    "id": "doc1",
    "content": "# Leave Policy\n\nEmployees are entitled to 20 days of paid leave annually. Sick leave is capped at 10 days. Leave requests must be approved by managers."
  },
  {
    "id": "doc2",
    "content": "# Remote Work Policy\n\nEmployees may work remotely up to 3 days per week. Full remote work is only allowed for senior staff with approval."
  },
  {
    "id": "doc3",
    "content": "# Travel Reimbursement Policy\n\nEmployees will be reimbursed for travel expenses including flights, hotels, and meals. Receipts must be submitted within 30 days."
  },
  {
    "id": "doc4",
    "content": "# IT Security Policy\n\nAll employees must use two-factor authentication. Passwords must be rotated every 90 days. Sharing credentials is strictly prohibited."
  },
  {
    "id": "doc5",
    "content": "# Expense Policy\n\nEmployees can claim office-related expenses up to $1000 per year. All claims must be approved by finance."
  },
  {
    "id": "doc6",
    "content": "# Promotion Policy\n\nEmployees are eligible for promotion after 2 years of service. Performance reviews are conducted annually."
  },
  {
    "id": "doc7",
    "content": "# Termination Policy\n\nEmployees may be terminated for misconduct or poor performance. A notice period of 30 days is required."
  },
  {
    "id": "doc8",
    "content": "# Training Policy\n\nEmployees are encouraged to attend training programs. The company covers up to $2000 annually for training costs."
  },
  {
    "id": "doc9",
    "content": "# Work Hours Policy\n\nStandard work hours are 9 AM to 6 PM. Overtime must be approved by managers."
  },
  {
    "id": "doc10",
    "content": "# Data Privacy Policy\n\nEmployee data must be handled securely. Access is restricted to authorized personnel only."
  }
]

## queries

Test Queries (important for evaluation)
A. Simple factual queries
What is the annual leave entitlement?
How many remote work days are allowed per week?
What is the notice period for termination?
B. Cross-document reasoning (critical)
Compare leave policy and remote work policy
What benefits are provided for both travel and training?
What approvals are required across expense and travel policies?
C. Keyword-heavy queries (tests BM25)
What is the reimbursement deadline?
What is the password rotation policy?
What is the expense limit per year?
D. Missing context queries (should fail gracefully)
Why was the leave policy set to 20 days?
Who decided the promotion criteria?
What is the future plan for remote work?

Expected:

System should say “insufficient information”
E. Multi-hop reasoning
What policies require manager approval?
Which policies involve financial limits?