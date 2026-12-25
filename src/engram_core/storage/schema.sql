PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS traces (
    rowid INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    raw_text TEXT NOT NULL,
    clean_text TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'macos_app',
    edge_tags_json TEXT NOT NULL DEFAULT '[]',
    worth_extracting INTEGER NOT NULL DEFAULT 1,
    captured_at TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_traces_captured_at ON traces(captured_at DESC);

CREATE VIRTUAL TABLE IF NOT EXISTS traces_fts USING fts5(
    clean_text,
    raw_text,
    edge_tags_json,
    content='traces',
    content_rowid='rowid',
    tokenize='unicode61'
);

CREATE TRIGGER IF NOT EXISTS traces_ai AFTER INSERT ON traces BEGIN
    INSERT INTO traces_fts(rowid, clean_text, raw_text, edge_tags_json)
    VALUES (new.rowid, new.clean_text, new.raw_text, new.edge_tags_json);
END;

CREATE TRIGGER IF NOT EXISTS traces_ad AFTER DELETE ON traces BEGIN
    INSERT INTO traces_fts(traces_fts, rowid, clean_text, raw_text, edge_tags_json)
    VALUES ('delete', old.rowid, old.clean_text, old.raw_text, old.edge_tags_json);
END;

CREATE TABLE IF NOT EXISTS engrams (
    rowid INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL,
    topic TEXT NOT NULL,
    statement TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    superseded_by TEXT REFERENCES engrams(id),
    evolved_from TEXT REFERENCES engrams(id),
    source_trace_ids_json TEXT NOT NULL DEFAULT '[]',
    confidence REAL NOT NULL DEFAULT 0.9,
    valid_from TEXT NOT NULL,
    valid_until TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_engrams_status_topic ON engrams(status, topic);
CREATE INDEX IF NOT EXISTS idx_engrams_valid_from ON engrams(valid_from DESC);

CREATE VIRTUAL TABLE IF NOT EXISTS engrams_fts USING fts5(
    topic,
    statement,
    content='engrams',
    content_rowid='rowid',
    tokenize='unicode61'
);

CREATE TRIGGER IF NOT EXISTS engrams_ai AFTER INSERT ON engrams BEGIN
    INSERT INTO engrams_fts(rowid, topic, statement)
    VALUES (new.rowid, new.topic, new.statement);
END;

CREATE TRIGGER IF NOT EXISTS engrams_ad AFTER DELETE ON engrams BEGIN
    INSERT INTO engrams_fts(engrams_fts, rowid, topic, statement)
    VALUES ('delete', old.rowid, old.topic, old.statement);
END;

CREATE TRIGGER IF NOT EXISTS engrams_au AFTER UPDATE ON engrams BEGIN
    INSERT INTO engrams_fts(engrams_fts, rowid, topic, statement)
    VALUES ('delete', old.rowid, old.topic, old.statement);
    INSERT INTO engrams_fts(rowid, topic, statement)
    VALUES (new.rowid, new.topic, new.statement);
END;

CREATE TABLE IF NOT EXISTS synapses (
    id TEXT PRIMARY KEY,
    source_engram_id TEXT NOT NULL REFERENCES engrams(id),
    target_engram_id TEXT NOT NULL REFERENCES engrams(id),
    relation TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS echoes (
    id TEXT PRIMARY KEY,
    trigger_trace_id TEXT NOT NULL REFERENCES traces(id),
    related_engram_ids_json TEXT NOT NULL DEFAULT '[]',
    prompt_question TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'unread',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_echoes_status ON echoes(status, created_at DESC);
