import sqlite3
import csv
import os

ROOT = os.path.dirname(os.path.dirname(__file__))
DB = os.path.join(ROOT, 'smartinsure.db')
CSV = os.path.join(ROOT, 'policies.csv')

schema = '''
CREATE TABLE IF NOT EXISTS policies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    policy_id TEXT UNIQUE,
    name TEXT,
    type TEXT,
    premium INTEGER,
    coverage INTEGER,
    benefits TEXT,
    active INTEGER DEFAULT 1
);
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id TEXT UNIQUE,
    name TEXT,
    email TEXT,
    phone TEXT,
    dob TEXT,
    address TEXT
);

CREATE TABLE IF NOT EXISTS claims (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT UNIQUE,
    customer_id TEXT,
    policy_id TEXT,
    amount INTEGER,
    status TEXT,
    created_at TEXT,
    details TEXT
);
CREATE TABLE IF NOT EXISTS purchases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    purchase_id TEXT UNIQUE,
    customer_name TEXT,
    customer_email TEXT,
    policy_id TEXT,
    purchase_date TEXT,
    status TEXT
);
'''

sample_csv = '''policy_id,name,type,premium,coverage,benefits
POL-101,Smart Life Secure Plus,Life,8500,2500,Life cover;Critical illness;Flexible premiums
POL-204,Health Benefit Max,Health,15200,1200,Hospitalisation;Cashless;Network hospitals
POL-331,SecureDrive Plus,Vehicle,6100,800,Accident cover;Roadside assistance;Third-party
POL-415,Family Shield Elite,Family,12000,1800,Spouse and dependents cover;Maternity;Education benefit
POL-502,Golden Retirement Plan,Retirement,9500,3000,Guaranteed payout;Annuity options;Tax benefit
'''


def ensure_csv():
    if not os.path.exists(CSV):
        with open(CSV, 'w', newline='', encoding='utf-8') as f:
            f.write(sample_csv)


def seed():
    ensure_csv()
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.executescript(schema)
    with open(CSV, 'r', encoding='utf-8') as fh:
        reader = csv.DictReader(fh)
        for r in reader:
            cur.execute('INSERT OR IGNORE INTO policies (policy_id, name, type, premium, coverage, benefits, active) VALUES (?,?,?,?,?,?,1)',
                        (r['policy_id'], r['name'], r['type'], int(r['premium']), int(r['coverage']), r['benefits']))
    # seed sample customers
    customers = [
        ('CUST-001', 'Asha Mehta', 'asha.mehta@example.com', '9000000001', '1984-05-12', 'Mumbai'),
        ('CUST-002', 'Rahul Sharma', 'rahul.sharma@example.com', '9000000002', '1990-11-02', 'Delhi'),
        ('CUST-003', 'Sita Reddy', 'sita.reddy@example.com', '9000000003', '1978-03-22', 'Bengaluru')
    ]
    for c in customers:
        cur.execute('INSERT OR IGNORE INTO customers (customer_id, name, email, phone, dob, address) VALUES (?,?,?,?,?,?)', c)

    # seed sample claims
    claims = [
        ('CLM-1001', 'CUST-001', 'POL-204', 50000, 'Pending', '2026-08-01', 'Hospitalisation for appendicitis'),
        ('CLM-1002', 'CUST-002', 'POL-331', 7500, 'Approved', '2026-07-20', 'Minor vehicle damage'),
        ('CLM-1003', 'CUST-003', 'POL-101', 120000, 'Rejected', '2026-06-15', 'Critical illness claim - documentation incomplete')
    ]
    for cl in claims:
        cur.execute('INSERT OR IGNORE INTO claims (claim_id, customer_id, policy_id, amount, status, created_at, details) VALUES (?,?,?,?,?,?,?)', cl)
    conn.commit()
    conn.close()
    print('Seed complete. DB:', DB)

if __name__ == '__main__':
    seed()
