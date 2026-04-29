from typing import Literal

Jurisdiction = Literal["eu", "fedramp"]
LocationHint = Literal["wnam", "enam", "weur", "eeur", "apac", "oc"]
ReplicationMode = Literal["auto", "disabled"]
ServedByRegion = Literal["WNAM", "ENAM", "WEUR", "EEUR", "APAC", "OC"]
ImportAction = Literal["init", "ingest", "poll"]
ExportOutputFormat = Literal["polling"]
ExportStatus = Literal["complete", "error"]
ImportStatus = Literal["complete", "error"]
