CREATE TABLE board_tasks(
 account_id TEXT NOT NULL REFERENCES accounts(id), connection_id TEXT NOT NULL, board TEXT NOT NULL, id TEXT NOT NULL,
 task_json TEXT NOT NULL CHECK(json_valid(task_json)), history_json TEXT NOT NULL CHECK(json_valid(history_json)),
 seen_epoch INTEGER NOT NULL, reported_version TEXT, commitment_id TEXT,
 PRIMARY KEY(account_id,connection_id,id)
);
CREATE TABLE board_milestones(
 account_id TEXT NOT NULL REFERENCES accounts(id), connection_id TEXT NOT NULL, board TEXT NOT NULL, name TEXT NOT NULL,
 target TEXT NOT NULL, members TEXT NOT NULL CHECK(json_valid(members)),
 PRIMARY KEY(account_id,connection_id,name)
);
