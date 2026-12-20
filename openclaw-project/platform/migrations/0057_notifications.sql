CREATE TABLE notification_preferences (
 account_id TEXT NOT NULL REFERENCES accounts(id), actor_id TEXT NOT NULL,
 kind TEXT NOT NULL, settings TEXT NOT NULL CHECK(json_valid(settings)),
 PRIMARY KEY(account_id,actor_id,kind)
);
CREATE TABLE notification_outbox (
 account_id TEXT NOT NULL REFERENCES accounts(id), actor_id TEXT NOT NULL,
 id TEXT NOT NULL, kind TEXT NOT NULL, event_key TEXT NOT NULL,
 conversation_id TEXT, subject TEXT NOT NULL, body TEXT NOT NULL,
 urgent INTEGER NOT NULL, created_epoch INTEGER NOT NULL,
 PRIMARY KEY(account_id,actor_id,id), UNIQUE(account_id,actor_id,kind,event_key)
);
CREATE TABLE notification_delivery (
 account_id TEXT NOT NULL, actor_id TEXT NOT NULL, id TEXT NOT NULL,
 channel TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN ('pending','sending','delivered','cancelled','uncertain')),
 due_epoch INTEGER NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
 receipt TEXT, batch TEXT,
 PRIMARY KEY(account_id,actor_id,id,channel),
 FOREIGN KEY(account_id,actor_id,id) REFERENCES notification_outbox(account_id,actor_id,id) ON DELETE CASCADE
);
CREATE INDEX notification_due ON notification_delivery(state,due_epoch);
