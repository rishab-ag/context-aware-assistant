"""Conservative identity matching; no persistence or fuzzy merging."""
import re
from pilot.memory.schemas import Account, EntityReference, ProposedMemory


def _contains(text: str, name: str) -> bool:
    if not name.strip():
        return False
    return re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", text, re.IGNORECASE) is not None


def _matches(text: str, account: Account) -> bool:
    return any(_contains(text, name) for name in (account.name, *account.aliases))


def _mentioned(text: str, accounts: tuple[Account, ...]) -> list[Account]:
    spans = []
    for account in accounts:
        for name in (account.name, *account.aliases):
            if not name.strip():
                continue
            for hit in re.finditer(r"(?<!\w)" + re.escape(name) + r"(?!\w)", text, re.IGNORECASE):
                spans.append((hit.start(), hit.end(), account))
    result = []
    for start, end, account in spans:
        if any(other_start <= start and other_end >= end and (other_start, other_end) != (start, end) for other_start, other_end, _ in spans):
            continue
        if account not in result:
            result.append(account)
    return result


class EntityResolver:
    def resolve(self, proposal: ProposedMemory, source: str, recent_user_text: str, accounts: tuple[Account, ...]) -> EntityReference:
        ref = (proposal.account_reference or "").strip()
        source_matches = _mentioned(source, accounts)
        quote_matches = _mentioned(proposal.source_quote, accounts)
        direct = [a for a in accounts if ref and any(ref.casefold() == name.casefold() for name in (a.name, *a.aliases))]
        if len(direct) > 1:
            return EntityReference(status="ambiguous", account_id=None, name=ref, stakeholder_id=None, reason="Account name or alias is shared")
        chosen = None
        if len(direct) == 1:
            account = direct[0]
            if account in quote_matches:
                chosen = account
            elif source_matches:
                if len(source_matches) == 1 and source_matches[0] == account:
                    chosen = account
                else:
                    return EntityReference(status="ambiguous", account_id=None, name=ref, stakeholder_id=None, reason="Multiple or conflicting explicit account references")
            else:
                recent = []
                for turn in reversed(recent_user_text.split("\n")):
                    recent = _mentioned(turn, accounts)
                    if recent:
                        break
                if len(recent) == 1 and recent[0] == account:
                    chosen = account
                else:
                    return EntityReference(status="ambiguous" if len(recent) > 1 else "unresolved", account_id=None, name=ref, stakeholder_id=None, reason="Context does not uniquely establish account")
        elif ref and _contains(proposal.source_quote, ref):
            return EntityReference(status="new", account_id=None, name=ref, stakeholder_id=None, reason="Explicit candidate name in source quotation; not persisted")
        elif source_matches:
            return EntityReference(status="ambiguous" if len(source_matches) > 1 else "unresolved", account_id=None, name=ref or None, stakeholder_id=None, reason="Model reference does not match the explicit account")
        else:
            return EntityReference(status="unresolved", account_id=None, name=ref or None, stakeholder_id=None, reason="No grounded account reference")
        contacts = [s for s in chosen.stakeholders if any(_contains(proposal.subject, name) for name in (s.name, *s.aliases, *s.roles))]
        if len(contacts) > 1:
            return EntityReference(status="ambiguous", account_id=chosen.account_id, name=chosen.name, stakeholder_id=None, reason="Stakeholder reference is shared")
        return EntityReference(status="resolved", account_id=chosen.account_id, name=chosen.name, stakeholder_id=contacts[0].stakeholder_id if contacts else None, reason="Exact known account reference")
