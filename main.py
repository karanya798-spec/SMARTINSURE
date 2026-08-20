from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sqlite3
import os
from typing import List, Dict, Any, Optional
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'smartinsure.db')

app = FastAPI(title='SmartInsure API')

# Allow local static front-end to call API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8000", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve the static frontend from project root so backend can host both API and UI (useful for single-service deploys)
try:
    from fastapi.staticfiles import StaticFiles
    static_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    app.mount('/', StaticFiles(directory=static_root, html=True), name='static')
except Exception:
    pass

class Profile(BaseModel):
    age: int
    income: int
    dependents: int = 0
    health_conditions: List[str] = []
    owns_vehicle: bool = False
    desired_coverage: int = 0  # in thousands


class PolicyIn(BaseModel):
    policy_id: str
    name: str
    type: str
    premium: int
    coverage: int
    benefits: str
    active: int = 1


class PolicyUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[str] = None
    premium: Optional[int] = None
    coverage: Optional[int] = None
    benefits: Optional[str] = None
    active: Optional[int] = None


def get_db_connection():
    conn = sqlite3.connect(os.path.abspath(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


ADMIN_TOKEN = os.environ.get('SMARTINSURE_ADMIN_TOKEN', 'admin-secret')

def admin_required(x_admin_token: Optional[str] = Header(None)):
    if x_admin_token != ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail='Unauthorized')
    return True


@app.get('/api/policies')
def list_policies():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT id, policy_id, name, type, premium, coverage, benefits, active FROM policies WHERE active=1')
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return {'policies': rows}


@app.get('/api/policy/{pid}')
def get_policy(pid: str):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT id, policy_id, name, type, premium, coverage, benefits, active FROM policies WHERE policy_id=?', (pid,))
    row = cur.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail='Policy not found')
    return dict(row)


@app.get('/api/admin/policies')
def admin_list_policies(admin: bool = Depends(admin_required)):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT id, policy_id, name, type, premium, coverage, benefits, active FROM policies')
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return {'policies': rows}


@app.post('/api/admin/policies')
def admin_create_policy(p: PolicyIn, admin: bool = Depends(admin_required)):
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute('INSERT INTO policies (policy_id, name, type, premium, coverage, benefits, active) VALUES (?,?,?,?,?,?,?)',
                    (p.policy_id, p.name, p.type, p.premium, p.coverage, p.benefits, p.active))
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=str(e))
    cur.execute('SELECT id, policy_id, name, type, premium, coverage, benefits, active FROM policies WHERE policy_id=?', (p.policy_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row)


@app.put('/api/admin/policies/{policy_id}')
def admin_update_policy(policy_id: str, upd: PolicyUpdate, admin: bool = Depends(admin_required)):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT id FROM policies WHERE policy_id=?', (policy_id,))
    if not cur.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail='Policy not found')
    fields = []
    values = []
    for key in ('name', 'type', 'premium', 'coverage', 'benefits', 'active'):
        val = getattr(upd, key, None)
        if val is not None:
            fields.append(f"{key}=?")
            values.append(val)
    if fields:
        values.append(policy_id)
        cur.execute(f"UPDATE policies SET {', '.join(fields)} WHERE policy_id=?", tuple(values))
        conn.commit()
    cur.execute('SELECT id, policy_id, name, type, premium, coverage, benefits, active FROM policies WHERE policy_id=?', (policy_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row)


@app.delete('/api/admin/policies/{policy_id}')
def admin_delete_policy(policy_id: str, admin: bool = Depends(admin_required)):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT id FROM policies WHERE policy_id=?', (policy_id,))
    if not cur.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail='Policy not found')
    cur.execute('UPDATE policies SET active=0 WHERE policy_id=?', (policy_id,))
    conn.commit()
    conn.close()
    return {'detail': 'Policy deactivated'}


@app.get('/api/admin/stats')
def admin_stats(admin: bool = Depends(admin_required)):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT COUNT(*) as total FROM policies')
    total = cur.fetchone()['total']
    cur.execute('SELECT COUNT(*) as active FROM policies WHERE active=1')
    active = cur.fetchone()['active']
    conn.close()
    return {'total_policies': total, 'active_policies': active}


@app.get('/api/admin/customers')
def admin_list_customers(admin: bool = Depends(admin_required)):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT id, customer_id, name, email, phone, dob, address FROM customers')
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return {'customers': rows}


@app.get('/api/admin/claims')
def admin_list_claims(status: Optional[str] = None, admin: bool = Depends(admin_required)):
    conn = get_db_connection()
    cur = conn.cursor()
    if status:
        cur.execute('SELECT id, claim_id, customer_id, policy_id, amount, status, created_at, details FROM claims WHERE status=?', (status,))
    else:
        cur.execute('SELECT id, claim_id, customer_id, policy_id, amount, status, created_at, details FROM claims')
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return {'claims': rows}


class ClaimUpdate(BaseModel):
    status: Optional[str] = None
    details: Optional[str] = None


class PurchaseIn(BaseModel):
    customer_name: str
    customer_email: str
    policy_id: str


@app.post('/api/purchase')
def create_purchase(p: PurchaseIn):
    conn = get_db_connection()
    cur = conn.cursor()
    purchase_id = f"PUR-{int(datetime.utcnow().timestamp())}"
    now = datetime.utcnow().isoformat()
    try:
        cur.execute('INSERT INTO purchases (purchase_id, customer_name, customer_email, policy_id, purchase_date, status) VALUES (?,?,?,?,?,?)',
                    (purchase_id, p.customer_name, p.customer_email, p.policy_id, now, 'Active'))
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=str(e))
    cur.execute('SELECT id, purchase_id, customer_name, customer_email, policy_id, purchase_date, status FROM purchases WHERE purchase_id=?', (purchase_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row)


@app.put('/api/admin/claims/{claim_id}')
def admin_update_claim(claim_id: str, upd: ClaimUpdate, admin: bool = Depends(admin_required)):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT id FROM claims WHERE claim_id=?', (claim_id,))
    if not cur.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail='Claim not found')
    fields = []
    values = []
    if upd.status is not None:
        fields.append('status=?')
        values.append(upd.status)
    if upd.details is not None:
        fields.append('details=?')
        values.append(upd.details)
    if fields:
        values.append(claim_id)
        cur.execute(f"UPDATE claims SET {', '.join(fields)} WHERE claim_id=?", tuple(values))
        conn.commit()
    cur.execute('SELECT id, claim_id, customer_id, policy_id, amount, status, created_at, details FROM claims WHERE claim_id=?', (claim_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row)


@app.post('/api/profile')
def recommend(profile: Profile):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT policy_id, name, type, premium, coverage, benefits FROM policies WHERE active=1')
    policies = [dict(r) for r in cur.fetchall()]

    # Compute simple risk profile for the user (explainable)
    risk = 50
    risk_reasons: List[str] = []
    if profile.age >= 65:
        risk += 20
        risk_reasons.append('Age over 65 increases risk')
    elif profile.age >= 50:
        risk += 10
        risk_reasons.append('Age 50-64 increases risk slightly')
    else:
        risk_reasons.append('Age within lower-risk range')

    if len(profile.health_conditions) > 0:
        risk += 20
        risk_reasons.append('Known health conditions increase risk')
    if profile.dependents > 2:
        risk += 5
        risk_reasons.append('Multiple dependents increase coverage needs')
    # normalize
    risk = max(0, min(100, risk))

    recommendations: List[Dict[str, Any]] = []

    for p in policies:
        # component-based scoring (explainable)
        breakdown: Dict[str, Any] = {}

        # income fit: 0-20 (higher income relative to premium -> higher score)
        try:
            affordability_ratio = profile.income / max(1, p['premium'])
        except Exception:
            affordability_ratio = 0
        if affordability_ratio >= 10:
            inc_score = 20
            inc_reason = 'Premium affordable for your income'
        elif affordability_ratio >= 5:
            inc_score = 12
            inc_reason = 'Premium likely affordable'
        elif affordability_ratio >= 2:
            inc_score = 6
            inc_reason = 'Premium may be manageable'
        else:
            inc_score = 0
            inc_reason = 'Premium likely high for your income'
        breakdown['income_fit'] = {'score': inc_score, 'reason': inc_reason}

        # coverage fit: 0-30 (closer to desired_coverage scores higher)
        cov_score = 0
        cov_reason = 'No desired coverage given'
        if profile.desired_coverage > 0:
            cov_diff = abs(profile.desired_coverage - p['coverage'])
            rel = cov_diff / max(1, p['coverage'])
            if rel == 0:
                cov_score = 30
                cov_reason = 'Exact coverage match'
            elif rel <= 0.2:
                cov_score = 20
                cov_reason = 'Coverage closely matches desired amount'
            elif rel <= 0.5:
                cov_score = 10
                cov_reason = 'Coverage somewhat differs from desired amount'
            else:
                cov_score = 2
                cov_reason = 'Coverage differs significantly from desired amount'
        breakdown['coverage_fit'] = {'score': cov_score, 'reason': cov_reason}

        # age/eligibility: 0-15
        age_score = 0
        age_reason = 'No age-specific preference'
        t = p['type'].lower()
        if t == 'life':
            if 21 <= profile.age <= 60:
                age_score = 12
                age_reason = 'Good age for life policy'
            else:
                age_score = 3
                age_reason = 'Age outside ideal range for life policy'
        elif t == 'health' and len(profile.health_conditions) > 0:
            age_score = 10
            age_reason = 'Health policy matches your conditions'
        elif t == 'vehicle':
            if profile.owns_vehicle:
                age_score = 15
                age_reason = 'Vehicle ownership matches policy'
            else:
                age_score = 0
                age_reason = 'You do not own a vehicle'
        breakdown['eligibility'] = {'score': age_score, 'reason': age_reason}

        # dependents/family: 0-10
        dep_score = 0
        dep_reason = 'No dependents benefit'
        if t in ('family', 'family protection') and profile.dependents > 0:
            dep_score = 10
            dep_reason = 'Covers family dependents'
        breakdown['dependents_fit'] = {'score': dep_score, 'reason': dep_reason}

        # health flag bonus: 0-15
        health_score = 0
        health_reason = 'No special health considerations'
        if t == 'health' and len(profile.health_conditions) > 0:
            health_score = 12
            health_reason = 'Health policy recommended due to conditions'
        breakdown['health_fit'] = {'score': health_score, 'reason': health_reason}

        # final score aggregation and normalization
        raw = breakdown['income_fit']['score'] + breakdown['coverage_fit']['score'] + breakdown['eligibility']['score'] + breakdown['dependents_fit']['score'] + breakdown['health_fit']['score']
        match_score = int(max(0, min(100, raw)))

        recommendations.append({
            'policy_id': p['policy_id'],
            'name': p['name'],
            'type': p['type'],
            'premium': p['premium'],
            'coverage': p['coverage'],
            'match_score': match_score,
            'reasons': [v['reason'] for v in breakdown.values()],
            'breakdown': breakdown
        })

    recommendations.sort(key=lambda x: x['match_score'], reverse=True)
    conn.close()
    return {'risk_profile': {'score': int(risk), 'reasons': risk_reasons}, 'recommendations': recommendations[:8]}
