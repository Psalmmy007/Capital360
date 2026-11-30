"""Provisional use-of-proceeds screening of submitted descriptions."""

from dataclasses import dataclass
from hashlib import sha256 as calculate_sha256
from importlib.metadata import PackageNotFoundError, version
from io import BytesIO
from numbers import Integral
from pathlib import Path
import re
from typing import Any

import joblib


SCREENING_RULE_VERSION = 'screening-decision-1.1.0'
MAX_DESCRIPTION_LENGTH = 1500
LABELS = {
    0: 'No explicit environmental purpose',
    1: 'Insufficient evidence',
    2: 'Explicit environmental purpose',
}

# These operational rules are separate from the historical portfolio screen and the
# development benchmark. The expressions identify candidate mechanisms in English.
_ACTIVITIES = {
    'Recycling and reuse': (
        'SDG 12.5',
        r'\b(?:recycl(?:e[sd]?|ing|ers?)|upcycl\w*|second[ -]?hand|used (?:clothes|clothing|shoes|furniture)'
        r'|reus(?:e|ing) (?:materials?|packaging|containers?|products?)'
        r'|repair\w*\b.{0,55}\bextend\w* (?:the )?(?:useful |product )?life)\b',
    ),
    'Waste-to-resource': (
        'SDG 12.5',
        r'\b(?:bio[ -]?digester\w*\b|composting\b|waste[ -]to[ -]energy\b'
        r'|(?:process|convert|recover|turn)\w* (?:organic |food )?waste (?:as|into)\b.{1,35})',
    ),
    'Water efficiency': (
        'SDG 12.2',
        r'\b(?:drip irrigation|water[ -](?:saving|efficient)'
        r'|rainwater (?:harvest\w*|collect\w*|catchment)|reduc\w* water (?:use|consumption))\b',
    ),
    'Energy efficiency': (
        'SDG 12.2',
        r'\b(?:energy[ -](?:saving|efficient)|fuel[ -](?:saving|efficient)'
        r'|efficient cookstove\w*|improved cookstove\w*)\b',
    ),
    'Food loss prevention': (
        'SDG 12.3',
        r'\b(?:food preservation|preserv\w* food'
        r'|(?:prevent|reduc|minimiz|minimis|cut)\w* food (?:spoilage|loss|waste))\b',
    ),
    'Clean energy (adjacent)': (
        'SDG 7 (adjacent)',
        r'\b(?:solar|photovoltaic|biogas|renewable energy)\b',
    ),
}
_ACTIVITY_PATTERNS = [(name, target, re.compile(pattern, re.I)) for name, (target, pattern) in _ACTIVITIES.items()]
_AMBIGUOUS_TERMS = re.compile(
    r'\b(?:agricultur\w*|farm\w*|irrigation|fertili[sz]er\w*|organic|compost\w*|repair\w*'
    r'|recycl\w*|reus\w*|refrigerat\w*|waste|scrap|water (?:filter|purif\w*)|fuel|energy|stove\w*'
    r'|environmental\w*|sustainab\w*|eco[ -]?friendly|working capital|general operating expenses|business needs)\b',
    re.I,
)
_CLAUSE = re.compile(r'[^.!?;\n]+')
_WORDS = re.compile(r'[^\W\d_]+')
_NEGATIVE_OR_CONDITIONAL = re.compile(
    r"\b(?:not(?!\s+only\b)|no|never|without|neither|nor|exclud\w*|lack\w*|no longer"
    r"|can(?:not|['’]t)|won['’]t|doesn['’]t|rather than|instead of"
    r'|may|might|could|possibly|if|subject to|considering|unconfirmed)\b',
    re.I,
)
_WITHDRAWN = re.compile(
    r"\b(?:(?:is|are|was|were|will|would|has|have|had)\s+(?:not|never|no longer)\b"
    r"(?!\s+only\b)|won['’]t|cannot|can['’]t|excluded|cancelled|canceled|abandoned|ruled out"
    r'|(?:is|are|remains?)\s+(?:unconfirmed|optional|uncertain)'
    r'|(?:may|might|could)\s+(?:be considered|be added|be included))\b',
    re.I,
)
_NEGATIVE_PURPOSE = re.compile(
    r'\bno (?:environmental|resource[- ]efficiency|green) (?:activit(?:y|ies)|work|spending|component\w*|project\w*)\b',
    re.I,
)
_CONTRADICTION = re.compile(
    r'\b(?:but(?!\s+also\b)|however|in fact|instead(?!\s+of\b)|actually)\b.{0,55}'
    r'\b(?:solely|only|exclusively|(?:will|would) (?:fund|finance|buy|purchase|pay for)'
    r'|used for|going toward|revised to|changed to|no plans? to)\b',
    re.I,
)
_EXCLUSIVE_USE = re.compile(
    r'\b(?:loan|financing|funds?|proceeds|budget|funding)\b.{0,30}\b(?:only|solely|exclusively)\b',
    re.I,
)


@dataclass(frozen=True)
class ModelArtifact:
    status: str
    estimator: Any = None


def load_classifier(path: Path, *, sha256: str, sklearn_version: str) -> ModelArtifact:
    """Verify release-pinned bytes before loading the local Joblib file."""
    try:
        payload = path.read_bytes()
    except FileNotFoundError:
        return ModelArtifact('missing')
    except OSError:
        return ModelArtifact('invalid')

    if calculate_sha256(payload).hexdigest() != sha256:
        return ModelArtifact('checksum_mismatch')
    try:
        if version('scikit-learn') != sklearn_version:
            return ModelArtifact('version_mismatch')
    except PackageNotFoundError:
        return ModelArtifact('version_mismatch')

    try:
        # Load the same verified bytes rather than reopening the path after hashing.
        estimator = joblib.load(BytesIO(payload))
        if not callable(estimator.predict) or tuple(estimator.classes_) != tuple(LABELS):
            return ModelArtifact('invalid')
    except Exception:
        return ModelArtifact('invalid')
    return ModelArtifact('ready', estimator)


def _screen_evidence(text):
    evidence = []
    negative_purposes = []
    conflicting_clauses = []
    for clause_match in _CLAUSE.finditer(text):
        clause = clause_match.group().strip()
        hits = []
        for category, target, pattern in _ACTIVITY_PATTERNS:
            for match in pattern.finditer(clause):
                before = ' '.join(clause[:match.start()].split()[-8:])
                after = ' '.join(clause[match.end():].split()[:5])
                qualified = (
                    _NEGATIVE_OR_CONDITIONAL.search(before) or _WITHDRAWN.search(after)
                    or before.lower().endswith('non-')
                )
                hits.append({
                    'category': category, 'target': target, 'phrase': match.group(), 'clause': clause,
                    'status': 'Negated or uncertain' if qualified else 'Stated',
                })
        evidence.extend(hits)
        negative_purpose = _NEGATIVE_PURPOSE.search(clause)
        contradiction = _CONTRADICTION.search(clause)
        exclusive_use = _EXCLUSIVE_USE.search(clause) if not hits else None
        if negative_purpose or contradiction or exclusive_use:
            conflicting_evidence = {
                'category': 'Conflicting use of proceeds', 'target': 'No target assigned',
                'phrase': (negative_purpose or contradiction or exclusive_use).group(),
                'clause': clause, 'status': 'Negated or uncertain',
            }
            (negative_purposes if negative_purpose else conflicting_clauses).append(conflicting_evidence)
    return evidence + negative_purposes + (conflicting_clauses if evidence else [])


def _predict(text, model):
    if isinstance(model, ModelArtifact):
        if model.status != 'ready':
            return None, model.status
        model = model.estimator
    if model is None:
        return None, 'missing'
    try:
        prediction, = model.predict([text])
        if isinstance(prediction, bool) or not isinstance(prediction, Integral) or prediction not in LABELS:
            return None, 'inference_failed'
    except Exception:
        # Exception details can contain the submitted text. Return a status without logging them.
        return None, 'inference_failed'
    return int(prediction), 'ready'


def _result(decision, rule, prediction, evidence, scope, model_status, reason):
    return {
        'decision': decision,
        'rule': rule,
        'model': prediction,
        'evidence': evidence,
        'scope': scope,
        'review': decision != 0,
        'status': 'review_required' if decision == 1 else 'assessed',
        'model_status': model_status,
        'reason': reason,
        'rule_version': SCREENING_RULE_VERSION,
    }


def classify(text, model):
    """Combine source-text evidence and model output without persisting the description."""
    if not isinstance(text, str) or len(text) > MAX_DESCRIPTION_LENGTH or len(_WORDS.findall(text)) < 3:
        return _result(
            1, 1, None, [], 'Insufficient detail', 'not_evaluated',
            'Provide a description of what the financing will pay for, up to 1,500 characters.',
        )

    evidence = _screen_evidence(text)
    conflicting = any(hit['status'] != 'Stated' for hit in evidence)
    stated = [hit for hit in evidence if hit['status'] == 'Stated']
    direct = any(hit['target'] != 'SDG 7 (adjacent)' for hit in stated)
    scope = 'No narrow SDG 12 signal'
    if conflicting:
        scope = 'Conflicting or uncertain purpose'
    elif direct:
        scope = 'Direct SDG 12 signal'
    elif stated:
        scope = 'Adjacent clean-energy signal'

    rule = 0
    if conflicting or (not stated and _AMBIGUOUS_TERMS.search(text)):
        rule = 1
    elif stated:
        rule = 2
    prediction, model_status = _predict(text, model)
    if prediction is None:
        decision = 1
        reason = 'The text model could not complete the assessment. A reviewer must verify the stated use of proceeds.'
    elif conflicting:
        decision = 1
        reason = 'The description contains a negated, conditional or conflicting statement. Confirm the actual use of proceeds.'
    elif rule != prediction:
        decision = 1
        reason = 'The text model and evidence rule disagree. Ask for supporting documentation before assigning a sustainability label.'
    elif rule == 1:
        decision = 1
        reason = 'The description lacks a specific environmental mechanism. Request a more precise use of proceeds.'
    elif rule == 2:
        decision = 2
        reason = 'The submitted text names a potential activity. Verify the intended use of funds and supporting evidence.'
    else:
        decision = 0
        reason = 'The description provides no explicit environmental purpose. Reassess if more detail becomes available.'

    return _result(decision, rule, prediction, evidence, scope, model_status, reason)
