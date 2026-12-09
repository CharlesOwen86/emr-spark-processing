"""Local file and S3 URI helpers used by the Spark job and EMR step builder."""

from __future__ import annotations

from pathlib import Path

S3_SCHEMES = ("s3://", "s3a://", "s3n://")


def is_s3_uri(uri: str) -> bool:
    lowered = uri.strip().lower()
    return lowered.startswith(S3_SCHEMES)


def strip_scheme(uri: str) -> str:
    value = uri.strip()
    for scheme in S3_SCHEMES:
        if value.lower().startswith(scheme):
            return value[len(scheme) :]
    return value


def to_s3_uri(bucket: str, key: str) -> str:
    key = key.lstrip("/")
    return f"s3://{bucket}/{key}"


def to_spark_uri(uri: str, *, emr: bool | None = None) -> str:
    """EMR prefers EMRFS ``s3://``; local Hadoop S3A needs ``s3a://``."""
    raw = uri.strip()
    on_emr = running_on_emr() if emr is None else emr
    if not is_s3_uri(raw):
        return raw
    rest = strip_scheme(raw)
    return f"s3://{rest}" if on_emr else f"s3a://{rest}"


def running_on_emr() -> bool:
    return Path("/mnt/var/lib/info/job-flow.json").exists()


def guess_format(path: str) -> str:
    name = path.rstrip("/").split("/")[-1].lower()
    if name in {"csv"} or name.endswith(".csv"):
        return "csv"
    if name in {"json", "jsonl", "ndjson"} or name.endswith((".json", ".jsonl", ".ndjson")):
        return "json"
    return "unknown"


def expand_inputs(inputs: list[str], input_format: str = "auto") -> list[tuple[str, str]]:
    """Return ``(uri, csv|json)`` pairs for files, local folders, or S3 prefixes."""
    if input_format not in {"auto", "csv", "json"}:
        raise ValueError(f"unsupported input format: {input_format}")
    found: list[tuple[str, str]] = []
    for raw in inputs:
        uri = raw.strip()
        if not uri:
            continue
        if is_s3_uri(uri):
            fmt = input_format if input_format != "auto" else guess_format(uri)
            if fmt == "unknown":
                raise ValueError(f"Cannot infer format for {uri}; pass --input-format csv or json")
            found.append((uri.rstrip("/"), fmt))
            continue
        path = Path(uri)
        if path.is_file():
            fmt = input_format if input_format != "auto" else guess_format(path.name)
            if fmt == "unknown":
                raise ValueError(f"Cannot infer format for {path}")
            found.append((str(path.resolve()), fmt))
            continue
        if path.is_dir():
            for file in sorted(path.iterdir()):
                if not file.is_file():
                    continue
                fmt = guess_format(file.name)
                if fmt not in {"csv", "json"}:
                    continue
                if input_format in {"auto", fmt}:
                    found.append((str(file.resolve()), fmt))
            continue
        raise FileNotFoundError(uri)
    if not found:
        raise FileNotFoundError(f"no CSV/JSON inputs under {inputs!r}")
    return found


def join_output(output_uri: str, *parts: str) -> str:
    base = output_uri.rstrip("/")
    extra = "/".join(part.strip("/") for part in parts if part)
    return f"{base}/{extra}" if extra else base
