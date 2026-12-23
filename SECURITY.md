# Security policy

Research prototype; not production-qualified. Use only in authorized environments. This project accepts passive telemetry and does not provide active probing or automated enforcement.

Report security problems confidentially via the maintainer's GitHub security reporting interface if enabled; otherwise request a private reporting channel without sharing exploit details or sensitive logs in public issues. Please include version, affected component, impact and sanitized reproduction data. Do not upload credentials, real packet captures, private incident reports or identifiable telemetry.

Treat inputs as untrusted. Do not install unreviewed sensors on production systems. Models are data files, not executable pickle artifacts. Review upstream Warden limitations independently.

The local collector does not expose a server. Generated dashboards, SQLite, models, manifests and logs are private local files; deploy only in a directory controlled by the operator. Logical event retention is not a storage quota. Actual sensor attachment, network bridge authentication and incident response remain future independent security gates.
