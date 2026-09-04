"""
Industry Management API Router — endpoints for industry module configuration,
compliance checking, and fraud detection.
"""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from fastapi.responses import Response
from pydantic import BaseModel
from typing import Optional, Dict, List

from .base import get_module, list_modules, init_all_modules
from .fraud_detection import FraudDetectionEngine

import os
from io import BytesIO
from jose import jwt, JWTError

router = APIRouter(prefix='/industries', tags=['Industries'])

# Initialize modules and fraud engine on import
init_all_modules()
_fraud_engine = FraudDetectionEngine()


# ── Auth (self-contained, same convention as agents/workflows routers) ───────

SECRET_KEY = os.getenv('JWT_SECRET', 'change-me-in-production')
ALGORITHM = os.getenv('JWT_ALGORITHM', 'HS256')
oauth2_scheme = OAuth2PasswordBearer(tokenUrl='/auth/login')


async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {'id': int(payload['sub']), 'email': payload['email'], 'role': payload['role']}
    except JWTError:
        raise HTTPException(status_code=401, detail='Invalid or expired token')


# ── RBI FREE AI Framework routes (must be before /{name} catch-all) ──────

@router.get('/banking/free-ai-report')
async def get_free_ai_report(
    customer_name: str = 'Your Organisation',
    user=Depends(get_current_user),
):
    """
    Generate the full RBI FREE AI Framework compliance mapping report.
    Returns detailed per-sutra analysis with evidence, gaps, and remediations.
    """
    from .rbi_free_ai import generate_compliance_report
    report = generate_compliance_report(customer_name)
    return report


@router.get('/banking/free-ai-summary')
async def get_free_ai_summary(user=Depends(get_current_user)):
    """
    Quick compliance score overview for dashboard widgets.
    Returns overall score + per-sutra scores.
    """
    from .rbi_free_ai import generate_compliance_summary
    return generate_compliance_summary()


@router.get('/banking/free-ai-pdf')
async def download_free_ai_pdf(
    customer_name: str = 'Your Organisation',
    user=Depends(get_current_user),
):
    """
    Download the RBI FREE AI Framework compliance report as a branded PDF.
    Includes cover page, executive summary, per-sutra analysis,
    gap analysis, and remediation roadmap.
    """
    from .rbi_free_ai import generate_compliance_pdf
    try:
        pdf_bytes = generate_compliance_pdf(customer_name)
    except ImportError as e:
        raise HTTPException(
            status_code=500,
            detail=f'PDF generation dependency missing: {str(e)}. Install reportlab.',
        )
    return Response(
        content=pdf_bytes,
        media_type='application/pdf',
        headers={
            'Content-Disposition': (
                'attachment; '
                'filename=EnterpriseIQ_RBI_FREE_AI_Compliance_Report.pdf'
            ),
        },
    )


@router.get('/banking/free-ai-gaps')
async def get_free_ai_gaps(user=Depends(get_current_user)):
    """Get only the gap analysis and remediation roadmap."""
    from .rbi_free_ai import generate_compliance_report
    report = generate_compliance_report()
    return {
        'gaps': report['gaps'],
        'remediations': report['remediations'],
        'overall_score': report['overall_score'],
    }


# ── Schemas ──────────────────────────────────────────────────────────────────

class ValidateResponseRequest(BaseModel):
    response_text: str
    query_type: str = 'general'

class FraudCheckRequest(BaseModel):
    transaction_id: Optional[str] = None
    account_id: str
    amount: float
    type: str = 'transfer'
    timestamp: Optional[str] = None
    location: str = ''
    beneficiary: str = ''
    channel: str = 'online'

class FraudConfigRequest(BaseModel):
    amount_threshold_cash: Optional[int] = None
    amount_threshold_wire: Optional[int] = None
    velocity_max_per_hour: Optional[int] = None
    unusual_hour_start: Optional[int] = None
    unusual_hour_end: Optional[int] = None


# ── Routes ───────────────────────────────────────────────────────────────────

@router.get('')
async def list_industries(user=Depends(get_current_user)):
    """List all available industry modules with their configuration summary."""
    modules = list_modules()
    return {
        'industries': [m.get_config() for m in modules],
        'count': len(modules),
    }


@router.get('/{name}')
async def get_industry(name: str, user=Depends(get_current_user)):
    """Get detailed configuration for a specific industry module."""
    module = get_module(name)
    if not module:
        available = [m.name for m in list_modules()]
        raise HTTPException(
            status_code=404,
            detail=f'Industry module "{name}" not found. Available: {available}'
        )

    config = module.get_config()
    config['specialized_prompts'] = {
        k: v[:200] + '...' if len(v) > 200 else v
        for k, v in module.specialized_prompts.items()
    }
    return config


@router.get('/{name}/compliance-checklist')
async def get_compliance_checklist(name: str, user=Depends(get_current_user)):
    """Get the full compliance checklist for an industry module."""
    module = get_module(name)
    if not module:
        raise HTTPException(status_code=404, detail=f'Industry module "{name}" not found')

    checklist = module.get_compliance_checklist()
    return {
        'industry': name,
        'display_name': module.display_name,
        'checklist': checklist,
        'total_items': len(checklist),
        'critical_items': sum(1 for c in checklist if c.get('severity') == 'critical'),
        'high_items': sum(1 for c in checklist if c.get('severity') == 'high'),
    }


@router.get('/{name}/document-types')
async def get_document_types(name: str, user=Depends(get_current_user)):
    """Get supported document types for an industry module."""
    module = get_module(name)
    if not module:
        raise HTTPException(status_code=404, detail=f'Industry module "{name}" not found')

    return {
        'industry': name,
        'document_types': module.document_types,
        'count': len(module.document_types),
    }


@router.get('/{name}/prompts')
async def get_industry_prompts(name: str, user=Depends(get_current_user)):
    """Get available specialized prompts for an industry module."""
    module = get_module(name)
    if not module:
        raise HTTPException(status_code=404, detail=f'Industry module "{name}" not found')

    return {
        'industry': name,
        'prompts': {
            k: {'preview': v[:150] + '...', 'length': len(v)}
            for k, v in module.specialized_prompts.items()
        },
        'count': len(module.specialized_prompts),
    }


@router.post('/{name}/validate-response')
async def validate_response(name: str, req: ValidateResponseRequest,
                            user=Depends(get_current_user)):
    """
    Validate an AI-generated response against industry compliance rules.
    Checks for PII, classification leaks, missing disclaimers, etc.
    """
    module = get_module(name)
    if not module:
        raise HTTPException(status_code=404, detail=f'Industry module "{name}" not found')

    result = module.validate_response(req.response_text)
    result['industry'] = name
    result['query_type'] = req.query_type
    result['response_length'] = len(req.response_text)
    return result


@router.post('/{name}/fraud-check')
async def fraud_check(name: str, req: FraudCheckRequest,
                      user=Depends(get_current_user)):
    """
    Run fraud detection analysis on a transaction.
    Only available for the 'banking' industry module.
    """
    if name != 'banking':
        raise HTTPException(
            status_code=400,
            detail='Fraud detection is only available for the banking industry module'
        )

    transaction = {
        'id': req.transaction_id or f'TXN-MANUAL',
        'account_id': req.account_id,
        'amount': req.amount,
        'type': req.type,
        'timestamp': req.timestamp,
        'location': req.location,
        'beneficiary': req.beneficiary,
        'channel': req.channel,
    }

    result = _fraud_engine.analyze_transaction(transaction)
    return result


@router.get('/banking/fraud-alerts')
async def get_fraud_alerts(limit: int = 20, user=Depends(get_current_user)):
    """Get recent fraud detection alerts."""
    summary = _fraud_engine.get_alert_summary(max_alerts=limit)
    return summary


@router.get('/banking/fraud-report')
async def get_fraud_daily_report(user=Depends(get_current_user)):
    """Get the daily fraud monitoring report."""
    report = _fraud_engine.get_daily_report()
    return report


@router.post('/banking/fraud-demo')
async def run_fraud_demo(count: int = 50, user=Depends(get_current_user)):
    """
    Run fraud detection on demo transactions for testing/demonstration.
    Generates random transactions and analyzes them.
    """
    demo_engine = FraudDetectionEngine()
    results = demo_engine.run_demo_analysis(transaction_count=count)
    return results


@router.put('/banking/fraud-config')
async def update_fraud_config(req: FraudConfigRequest,
                              user=Depends(get_current_user)):
    """Update fraud detection thresholds (admin only)."""
    global _fraud_engine

    if user.get('role') != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required to modify fraud config')

    new_config = {}
    if req.amount_threshold_cash is not None:
        new_config['amount_threshold_cash'] = req.amount_threshold_cash
    if req.amount_threshold_wire is not None:
        new_config['amount_threshold_wire'] = req.amount_threshold_wire
    if req.velocity_max_per_hour is not None:
        new_config['velocity_max_per_hour'] = req.velocity_max_per_hour
    if req.unusual_hour_start is not None:
        new_config['unusual_hour_start'] = req.unusual_hour_start
    if req.unusual_hour_end is not None:
        new_config['unusual_hour_end'] = req.unusual_hour_end

    # Recreate engine with new config
    current_config = _fraud_engine.config.copy()
    current_config.update(new_config)
    _fraud_engine = FraudDetectionEngine(config=current_config)

    return {
        'status': 'updated',
        'config': _fraud_engine.config,
    }


# ── Healthcare-specific routes ───────────────────────────────────────────────

@router.post('/healthcare/anonymize')
async def anonymize_text(text: str, user=Depends(get_current_user)):
    """Anonymize PHI in text (HIPAA compliance tool)."""
    module = get_module('healthcare')
    if not module:
        raise HTTPException(status_code=500, detail='Healthcare module not initialized')

    result = module.anonymize_text(text)
    return result


# ── Defence-specific routes ──────────────────────────────────────────────────

@router.post('/defence/classify')
async def classify_document(text: str, user=Depends(get_current_user)):
    """Determine classification level of document content."""
    module = get_module('defence')
    if not module:
        raise HTTPException(status_code=500, detail='Defence module not initialized')

    result = module.classify_document(text)
    return result


@router.post('/defence/redact')
async def redact_classified(text: str, user=Depends(get_current_user)):
    """Redact classified markers and sensitive content from text."""
    module = get_module('defence')
    if not module:
        raise HTTPException(status_code=500, detail='Defence module not initialized')

    result = module.redact_classified(text)
    return result
