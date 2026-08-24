"""
Fraud Detection Engine — Real-time transaction monitoring for banking.

Provides:
- Rule-based fraud detection (amount, velocity, time, geography)
- Risk scoring (0-100)
- Alert generation and aggregation
- Daily fraud report generation
- Demo data generator for testing
"""

import random
from datetime import datetime, timedelta
from typing import Dict, List, Optional


class FraudDetectionEngine:
    """
    Real-time fraud detection engine for banking transactions.
    Uses rule-based checks with configurable thresholds.
    """

    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize with configurable thresholds.

        Args:
            config: Optional dict to override default thresholds.
        """
        defaults = {
            'amount_threshold_cash': 1000000,        # ₹10 lakh
            'amount_threshold_wire': 500000,          # ₹5 lakh
            'amount_threshold_high': 5000000,         # ₹50 lakh
            'velocity_max_per_hour': 10,
            'velocity_max_per_day': 50,
            'unusual_hour_start': 23,                 # 11 PM
            'unusual_hour_end': 5,                    # 5 AM
            'structuring_threshold': 950000,          # Just below ₹10 lakh (structuring detection)
            'structuring_window_hours': 24,
            'structuring_min_count': 3,
            'high_risk_countries': [
                'panama', 'cayman islands', 'british virgin islands',
                'belize', 'seychelles', 'vanuatu', 'marshall islands',
            ],
            'dormant_account_days': 180,
        }
        self.config = {**defaults, **(config or {})}
        self.alerts: List[Dict] = []
        self.transaction_history: List[Dict] = []

    def analyze_transaction(self, transaction: Dict) -> Dict:
        """
        Analyze a single transaction for fraud indicators.

        Args:
            transaction: {
                'id': str,
                'account_id': str,
                'amount': float,
                'type': str (cash/wire/transfer/pos/atm),
                'timestamp': datetime or ISO string,
                'location': str,
                'beneficiary': str (optional),
                'channel': str (branch/online/mobile/atm),
            }

        Returns:
            {
                'transaction_id': str,
                'risk_score': int (0-100),
                'risk_level': str (LOW/MEDIUM/HIGH/CRITICAL),
                'flags': list of flag dicts,
                'recommended_action': str,
                'requires_str': bool (STR filing needed),
                'analyzed_at': str (ISO timestamp),
            }
        """
        flags = []
        risk_score = 0
        amount = transaction.get('amount', 0)
        txn_type = transaction.get('type', 'transfer')
        location = transaction.get('location', '')
        channel = transaction.get('channel', 'online')

        # Parse timestamp
        timestamp = transaction.get('timestamp', datetime.now())
        if isinstance(timestamp, str):
            try:
                timestamp = datetime.fromisoformat(timestamp)
            except (ValueError, TypeError):
                timestamp = datetime.now()

        # ── Rule 1: Amount Threshold ─────────────────────────────────────────
        if txn_type in ('cash', 'atm') and amount >= self.config['amount_threshold_cash']:
            flags.append({
                'rule': 'AMOUNT_THRESHOLD',
                'severity': 'high',
                'description': f'Cash transaction ₹{amount:,.0f} exceeds ₹10 lakh CTR threshold',
                'regulation': 'RBI KYC Master Direction — Rule 9(1)(a)',
                'action': 'File Cash Transaction Report (CTR)',
            })
            risk_score += 25

        if txn_type == 'wire' and amount >= self.config['amount_threshold_wire']:
            flags.append({
                'rule': 'INTERNATIONAL_WIRE',
                'severity': 'medium',
                'description': f'International wire ₹{amount:,.0f} exceeds ₹5 lakh monitoring threshold',
                'regulation': 'FEMA guidelines / PMLA',
                'action': 'Verify purpose code and beneficiary details',
            })
            risk_score += 15

        if amount >= self.config['amount_threshold_high']:
            flags.append({
                'rule': 'HIGH_VALUE',
                'severity': 'high',
                'description': f'Transaction ₹{amount:,.0f} — enhanced due diligence required',
                'regulation': 'RBI KYC Master Direction — Para 38',
                'action': 'Enhanced Due Diligence (EDD) review',
            })
            risk_score += 20

        # ── Rule 2: Structuring Detection ────────────────────────────────────
        # Multiple transactions just below reporting threshold
        recent_txns = self._get_recent_transactions(
            transaction.get('account_id', ''),
            hours=self.config['structuring_window_hours']
        )
        near_threshold = [
            t for t in recent_txns
            if self.config['structuring_threshold'] <= t.get('amount', 0) < self.config['amount_threshold_cash']
        ]
        if len(near_threshold) >= self.config['structuring_min_count']:
            total = sum(t.get('amount', 0) for t in near_threshold)
            flags.append({
                'rule': 'STRUCTURING',
                'severity': 'critical',
                'description': (
                    f'Potential structuring detected: {len(near_threshold)} transactions '
                    f'near ₹10 lakh threshold (total: ₹{total:,.0f}) within 24 hours'
                ),
                'regulation': 'PMLA Section 12(1) — Structuring/Smurfing',
                'action': 'Immediate STR filing. Escalate to MLRO.',
            })
            risk_score += 35

        # ── Rule 3: Velocity Check ───────────────────────────────────────────
        hourly_txns = self._get_recent_transactions(
            transaction.get('account_id', ''), hours=1
        )
        if len(hourly_txns) >= self.config['velocity_max_per_hour']:
            flags.append({
                'rule': 'VELOCITY_HOURLY',
                'severity': 'high',
                'description': f'{len(hourly_txns)} transactions in last hour (threshold: {self.config["velocity_max_per_hour"]})',
                'regulation': 'Internal fraud detection policy',
                'action': 'Temporary account hold. Contact customer for verification.',
            })
            risk_score += 20

        # ── Rule 4: Unusual Time ─────────────────────────────────────────────
        hour = timestamp.hour
        if hour >= self.config['unusual_hour_start'] or hour <= self.config['unusual_hour_end']:
            flags.append({
                'rule': 'UNUSUAL_TIME',
                'severity': 'medium',
                'description': f'Transaction at {timestamp.strftime("%H:%M")} — outside normal banking hours',
                'regulation': 'Internal monitoring policy',
                'action': 'Flag for review. Check against customer profile.',
            })
            risk_score += 10

        # ── Rule 5: Geographic Anomaly ───────────────────────────────────────
        if any(country in location.lower() for country in self.config['high_risk_countries']):
            flags.append({
                'rule': 'HIGH_RISK_GEOGRAPHY',
                'severity': 'high',
                'description': f'Transaction involves high-risk jurisdiction: {location}',
                'regulation': 'FATF High-Risk Countries list / RBI circular',
                'action': 'Enhanced scrutiny. Verify source of funds.',
            })
            risk_score += 25

        # ── Rule 6: Round Amount ─────────────────────────────────────────────
        if amount >= 100000 and amount % 100000 == 0:
            flags.append({
                'rule': 'ROUND_AMOUNT',
                'severity': 'low',
                'description': f'Large round amount: ₹{amount:,.0f}',
                'regulation': 'Internal pattern detection',
                'action': 'Note for pattern analysis. No standalone action.',
            })
            risk_score += 5

        # ── Calculate Final Risk Level ───────────────────────────────────────
        risk_score = min(risk_score, 100)

        if risk_score >= 75:
            risk_level = 'CRITICAL'
            action = 'IMMEDIATE: Freeze transaction. Escalate to MLRO. File STR within 7 days.'
            requires_str = True
        elif risk_score >= 50:
            risk_level = 'HIGH'
            action = 'URGENT: Enhanced monitoring. Schedule customer review. Consider STR.'
            requires_str = False
        elif risk_score >= 25:
            risk_level = 'MEDIUM'
            action = 'MONITOR: Add to watchlist. File CTR if cash threshold met.'
            requires_str = False
        else:
            risk_level = 'LOW'
            action = 'ROUTINE: No action required. Continue standard monitoring.'
            requires_str = False

        result = {
            'transaction_id': transaction.get('id', f'TXN-{random.randint(100000, 999999)}'),
            'account_id': transaction.get('account_id', ''),
            'amount': amount,
            'risk_score': risk_score,
            'risk_level': risk_level,
            'flags': flags,
            'flag_count': len(flags),
            'recommended_action': action,
            'requires_str': requires_str,
            'analyzed_at': datetime.now().isoformat(),
        }

        # Store alert if medium+ risk
        if risk_score >= 25:
            self.alerts.append(result)

        # Store in history
        self.transaction_history.append(transaction)

        return result

    def _get_recent_transactions(self, account_id: str, hours: int = 1) -> List[Dict]:
        """Get recent transactions for an account from history."""
        if not account_id:
            return []
        cutoff = datetime.now() - timedelta(hours=hours)
        return [
            t for t in self.transaction_history
            if t.get('account_id') == account_id
            and self._parse_time(t.get('timestamp')) >= cutoff
        ]

    def _parse_time(self, ts) -> datetime:
        """Parse timestamp to datetime."""
        if isinstance(ts, datetime):
            return ts
        if isinstance(ts, str):
            try:
                return datetime.fromisoformat(ts)
            except (ValueError, TypeError):
                pass
        return datetime.now() - timedelta(days=365)  # Very old = won't match

    def get_alert_summary(self, max_alerts: int = 20) -> Dict:
        """
        Get summary of recent fraud alerts.
        Returns formatted summary for display.
        """
        recent = self.alerts[-max_alerts:] if self.alerts else []

        summary = {
            'total_alerts': len(self.alerts),
            'showing': len(recent),
            'critical': sum(1 for a in recent if a['risk_level'] == 'CRITICAL'),
            'high': sum(1 for a in recent if a['risk_level'] == 'HIGH'),
            'medium': sum(1 for a in recent if a['risk_level'] == 'MEDIUM'),
            'str_required': sum(1 for a in recent if a.get('requires_str')),
            'total_flagged_amount': sum(a.get('amount', 0) for a in recent),
            'alerts': recent,
            'generated_at': datetime.now().isoformat(),
        }
        return summary

    def get_daily_report(self) -> Dict:
        """
        Generate daily fraud monitoring report.
        Suitable for compliance officer dashboard.
        """
        today = datetime.now().date()
        today_alerts = [
            a for a in self.alerts
            if datetime.fromisoformat(a['analyzed_at']).date() == today
        ]
        today_txns = [
            t for t in self.transaction_history
            if self._parse_time(t.get('timestamp')).date() == today
        ]

        # Rule hit distribution
        rule_counts = {}
        for alert in today_alerts:
            for flag in alert.get('flags', []):
                rule = flag.get('rule', 'UNKNOWN')
                rule_counts[rule] = rule_counts.get(rule, 0) + 1

        return {
            'report_date': today.isoformat(),
            'total_transactions_monitored': len(today_txns),
            'total_alerts_generated': len(today_alerts),
            'critical_alerts': sum(1 for a in today_alerts if a['risk_level'] == 'CRITICAL'),
            'high_alerts': sum(1 for a in today_alerts if a['risk_level'] == 'HIGH'),
            'medium_alerts': sum(1 for a in today_alerts if a['risk_level'] == 'MEDIUM'),
            'str_filings_required': sum(1 for a in today_alerts if a.get('requires_str')),
            'total_flagged_amount': sum(a.get('amount', 0) for a in today_alerts),
            'rule_hit_distribution': rule_counts,
            'top_flagged_accounts': self._get_top_flagged_accounts(today_alerts),
            'generated_at': datetime.now().isoformat(),
            'report_status': 'complete',
        }

    def _get_top_flagged_accounts(self, alerts: List[Dict], limit: int = 5) -> List[Dict]:
        """Get accounts with most alerts."""
        account_counts = {}
        for alert in alerts:
            acc_id = alert.get('account_id', 'unknown')
            if acc_id not in account_counts:
                account_counts[acc_id] = {'account_id': acc_id, 'alert_count': 0, 'total_amount': 0}
            account_counts[acc_id]['alert_count'] += 1
            account_counts[acc_id]['total_amount'] += alert.get('amount', 0)

        sorted_accounts = sorted(account_counts.values(), key=lambda x: x['alert_count'], reverse=True)
        return sorted_accounts[:limit]

    @staticmethod
    def generate_demo_transactions(count: int = 50) -> List[Dict]:
        """
        Generate realistic demo transactions for testing.
        Includes a mix of normal and suspicious transactions.
        """
        accounts = [f'ACC-{random.randint(10000, 99999)}' for _ in range(10)]
        locations = [
            'Mumbai', 'Delhi', 'Bangalore', 'Chennai', 'Kolkata',
            'Panama City', 'Cayman Islands', 'London', 'Singapore', 'Dubai',
        ]
        channels = ['online', 'branch', 'mobile', 'atm']
        types = ['cash', 'wire', 'transfer', 'pos', 'atm']

        transactions = []
        base_time = datetime.now() - timedelta(hours=24)

        for i in range(count):
            # 80% normal, 20% suspicious
            is_suspicious = random.random() < 0.2

            if is_suspicious:
                amount = random.choice([
                    random.randint(950000, 999999),       # Just below threshold (structuring)
                    random.randint(1000000, 5000000),     # Above threshold
                    random.randint(5000000, 20000000),    # Very high value
                ])
                location = random.choice(['Panama City', 'Cayman Islands', 'Mumbai', 'Delhi'])
                hour_offset = random.choice([0.5, 1, 23, 23.5, 24])  # Late night
            else:
                amount = random.randint(100, 500000)
                location = random.choice(locations[:5])  # Normal Indian cities
                hour_offset = random.uniform(0, 14) + 9   # Normal hours (9 AM - 11 PM)

            timestamp = base_time + timedelta(hours=random.uniform(0, 24))
            if is_suspicious and random.random() < 0.3:
                # Set to unusual hours
                timestamp = timestamp.replace(hour=random.choice([0, 1, 2, 3, 4, 23]))

            transactions.append({
                'id': f'TXN-{100000 + i}',
                'account_id': random.choice(accounts),
                'amount': amount,
                'type': random.choice(types) if not is_suspicious else random.choice(['cash', 'wire']),
                'timestamp': timestamp.isoformat(),
                'location': location,
                'beneficiary': f'BEN-{random.randint(1000, 9999)}',
                'channel': random.choice(channels),
            })

        return transactions

    def run_demo_analysis(self, transaction_count: int = 50) -> Dict:
        """
        Run fraud detection on demo data and return complete results.
        Useful for demos and testing without real data.
        """
        transactions = self.generate_demo_transactions(transaction_count)
        results = []

        for txn in transactions:
            result = self.analyze_transaction(txn)
            results.append(result)

        return {
            'demo_mode': True,
            'transactions_analyzed': len(transactions),
            'results': results,
            'summary': self.get_alert_summary(),
            'daily_report': self.get_daily_report(),
        }
