from __future__ import annotations

import io
import json
from pathlib import Path
import zipfile

from atelier.services.collector import inspect_open_zip, UnsafeArchive


PARSER_VERSION = "assemblee-json-v2"

NOMINATIVE_CATEGORY_MAP = {
    "pours": "for",
    "contres": "against",
    "abstentions": "abstention",
    "nonVotants": "non_voting",
    "nonVotantsVolontaires": "non_voting",
}


def _unwrap(record):
    while isinstance(record, dict) and len(record) == 1 and next(iter(record)) in {"scrutin", "scrutins"}:
        record = next(iter(record.values()))
    return record


def iter_archive_records(source: Path | bytes, *, limit: int | None = None):
    """For pinned imports pass immutable verified bytes, not the original path."""
    count = 0
    data_source = io.BytesIO(source) if isinstance(source, bytes) else source
    try:
        with zipfile.ZipFile(data_source) as archive:
            infos = sorted(inspect_open_zip(archive), key=lambda item: item.filename)
            for info in infos:
                if info.is_dir() or not info.filename.lower().endswith(".json"):
                    continue
                if info.file_size > 10 * 1024 * 1024:
                    raise ValueError("assembly_member_too_large")
                with archive.open(info) as member:
                    data = member.read(10 * 1024 * 1024 + 1)
                if len(data) > 10 * 1024 * 1024:
                    raise ValueError("assembly_member_too_large")
                payload = json.loads(data.decode("utf-8-sig"))
                payload = _unwrap(payload)
                records = payload if isinstance(payload, list) else [payload]
                for record in records:
                    record = _unwrap(record)
                    if isinstance(record, dict):
                        yield record
                        count += 1
                        if limit is not None and count >= limit:
                            return
    except zipfile.BadZipFile as exc:
        raise UnsafeArchive("bad_zip") from exc
    finally:
        if isinstance(data_source, io.BytesIO):
            data_source.close()


def _nested(data, *paths, default=None):
    for path in paths:
        current = data
        try:
            for part in path.split("."):
                current = current[part]
            if current is not None:
                return current
        except (KeyError, TypeError):
            continue
    return default


def normalize_scrutiny(record: dict) -> dict:
    uid = str(_nested(record, "uid", "scrutin.uid", default=""))
    number = str(_nested(record, "numero", "numScrutin", default=""))
    date_value = str(_nested(record, "dateScrutin", "date", default=""))[:10]
    title = str(_nested(record, "titre", "objet.libelle", "objet", default=""))
    legislature = str(_nested(record, "legislature", default=""))
    synth = _nested(record, "syntheseVote", default={}) or {}
    counts = _nested(synth, "decompte", default={}) or {}
    for_count = _nested(counts, "pour", "pours", default=None)
    against = _nested(counts, "contre", "contres", default=None)
    abstention = _nested(counts, "abstentions", "abstention", default=None)
    if not number and uid:
        number = "".join(character for character in uid if character.isdigit())
    if not (number and date_value and title):
        raise ValueError("assembly_required_fields_missing")
    def integer(value):
        if type(value) is int or (isinstance(value, str) and value.isdecimal()):
            return int(value)
        if value is None or value == "" or isinstance(value, bool):
            return None
        raise ValueError("assembly_count_invalid")

    return {
        "source_identifier": number,
        "source_uid": uid,
        "institution": "Congrès du Parlement" if uid.startswith("VTCG") else "Assemblée nationale",
        "legislature": legislature,
        "occurred_on": date_value,
        "official_title": title,
        "official_vote_url": f"https://www.assemblee-nationale.fr/dyn/{legislature}/scrutins/{number}",
        "result_status": str(_nested(record, "sort.code", "sort.libelle", default="unknown")),
        "voters": integer(_nested(synth, "nombreVotants", default=None)),
        "expressed": integer(_nested(synth, "suffragesExprimes", default=None)),
        "count_for": integer(for_count),
        "count_against": integer(against),
        "count_abstention": integer(abstention),
        "nominative_status": "available",
        "raw": record,
        "parser_version": PARSER_VERSION,
    }


def _as_list(value):
    if value is None:
        return []
    if isinstance(value, dict) and "votant" in value:
        value = value["votant"]
    return value if isinstance(value, list) else [value]


ANNOTATION_VERSION = "assemblee-vote-annotations-v1"


def _delegated(value):
    if value is True or value == "true":
        return True
    if value is False or value == "false":
        return False
    return None


def _rectification_annotation(record, actor_ref):
    """Only recognize an explicit entry or a null field, not absence in all versions."""
    if "miseAuPoint" not in record:
        return "unknown", []
    field = record["miseAuPoint"]
    if field is None:
        return "source_field_null", []
    if not isinstance(field, dict):
        return "field_non_null_not_qualified", []
    entries = []
    for kind, data, category_map in (
        ("mise_au_point", field, NOMINATIVE_CATEGORY_MAP),
        ("dysfonctionnement", field.get("dysfonctionnement"), {"pour": "for", "contre": "against",
            "abstentions": "abstention", "nonVotants": "non_voting", "nonVotantsVolontaires": "non_voting"}),
    ):
        if not isinstance(data, dict):
            continue
        for raw_category, normalized in category_map.items():
            for item in _as_list(data.get(raw_category)):
                if isinstance(item, dict) and item.get("acteurRef") == actor_ref:
                    entry = {"kind": kind, "source_category": raw_category, "normalized_category": normalized,
                             "mandate_ref": str(item.get("mandatRef") or "")}
                    if entry not in entries:
                        entries.append(entry)
    return ("actor_entry_reported" if entries else "field_non_null_not_qualified"), entries


def validate_source_annotations(value):
    """Empty is legacy unknown; any populated annotation has a closed typed format."""
    if value == {}:
        return
    if (not isinstance(value, dict) or set(value) != {"format","delegated","rectification_state","rectification_entries","mandate_ref","group_ref"}
            or value["format"] != ANNOTATION_VERSION
            or (value["delegated"] is not None and type(value["delegated"]) is not bool)
            or value["rectification_state"] not in {"unknown","source_field_null","actor_entry_reported","field_non_null_not_qualified"}
            or not isinstance(value["rectification_entries"],list) or len(value["rectification_entries"]) > 20
            or any(not isinstance(value[k],str) or len(value[k])>120 for k in ("mandate_ref","group_ref"))):
        raise ValueError("assembly_source_annotations_invalid")
    if bool(value["rectification_entries"]) != (value["rectification_state"]=="actor_entry_reported"):
        raise ValueError("assembly_rectification_entries_inconsistent")
    for entry in value["rectification_entries"]:
        if (not isinstance(entry,dict) or set(entry)!={"kind","source_category","normalized_category","mandate_ref"}
                or entry["kind"] not in {"mise_au_point","dysfonctionnement"}
                or not isinstance(entry["mandate_ref"],str) or len(entry["mandate_ref"])>120
                or entry["normalized_category"] not in {"for","against","abstention","non_voting"}
                or entry["source_category"] not in {*NOMINATIVE_CATEGORY_MAP,"pour","contre"}):
            raise ValueError("assembly_rectification_entry_invalid")
        mapping = NOMINATIVE_CATEGORY_MAP if entry["kind"] == "mise_au_point" else {
            "pour":"for", "contre":"against", "abstentions":"abstention", "nonVotants":"non_voting", "nonVotantsVolontaires":"non_voting"}
        if mapping.get(entry["source_category"]) != entry["normalized_category"]:
            raise ValueError("assembly_rectification_category_invalid")


def source_annotations_payload(value):
    if not value:
        return {"format": None, "delegated": None, "rectification_state":"unknown",
                "rectification_entries": [], "mandate_ref":"", "group_ref":""}
    validate_source_annotations(value)
    return value


def iter_vote_observations(record: dict):
    """Produit seulement les positions nominativement publiées par la source.

    Une personne absente de ces rubriques n'est jamais reconstruite depuis la
    position majoritaire de son groupe.
    """
    groups = _nested(record, "ventilationVotes.organe.groupes.groupe", default=[]) or []
    groups = groups if isinstance(groups, list) else [groups]
    for group in groups:
        group_ref = str(group.get("organeRef") or "")
        nominative = _nested(group, "vote.decompteNominatif", default={}) or {}
        for raw_category, normalized in NOMINATIVE_CATEGORY_MAP.items():
            for voter in _as_list(nominative.get(raw_category)):
                if not isinstance(voter, dict) or not voter.get("acteurRef"):
                    continue
                state, entries = _rectification_annotation(record, voter["acteurRef"])
                annotations = {"format": ANNOTATION_VERSION, "delegated": _delegated(voter.get("parDelegation")),
                               "rectification_state": state, "rectification_entries": entries,
                               "mandate_ref": str(voter.get("mandatRef") or ""), "group_ref": group_ref}
                validate_source_annotations(annotations)
                yield {
                    "source_annotations": annotations,
                    "actor_ref": str(voter["acteurRef"]),
                    "mandate_ref": str(voter.get("mandatRef") or ""),
                    "group_ref": group_ref,
                    "source_category": raw_category,
                    "normalized_category": normalized,
                }


def find_vote_observation(record: dict, actor_ref: str) -> dict | None:
    matches = [item for item in iter_vote_observations(record) if item["actor_ref"] == actor_ref]
    if len(matches) > 1:
        raise ValueError("assembly_duplicate_actor_observation")
    return matches[0] if matches else None
