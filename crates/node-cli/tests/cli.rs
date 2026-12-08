//! Exercise the shipped executable across independent database opens.

use p2p_node_core::tasks::{TaskId, TaskState, TaskStore};
use p2p_storage_sqlite::{lease::DatabaseLease, SqliteTaskStore};
use std::path::PathBuf;
use std::process::{Command, Output};

fn invoke(args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_p2p-node"))
        .args(args)
        .output()
        .unwrap()
}

struct TestDirectory(PathBuf);

impl TestDirectory {
    fn new() -> Self {
        let path = std::env::temp_dir().join(format!(
            "p2p-cli-test-{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        std::fs::create_dir(&path).unwrap();
        Self(path)
    }
}

impl Drop for TestDirectory {
    fn drop(&mut self) {
        // Only known files within this unique test directory; never recurse.
        for name in ["node.db", "node.db.owner.lock", "node.db-journal"] {
            let _ = std::fs::remove_file(self.0.join(name));
        }
        let _ = std::fs::remove_dir(&self.0);
    }
}

#[test]
fn completed_diagnostic_persists_across_processes_and_is_idempotent() {
    let directory = TestDirectory::new();
    let database = directory.0.join("node.db");
    let path = database.to_str().unwrap();
    let first = invoke(&["diagnostic", "run", path, "smoke-01"]);
    assert!(
        first.status.success(),
        "{}",
        String::from_utf8_lossy(&first.stderr)
    );
    assert!(String::from_utf8_lossy(&first.stdout).contains("\"state\":\"succeeded\""));
    let repeated = invoke(&["diagnostic", "run", path, "smoke-01"]);
    assert!(repeated.status.success());
    assert_eq!(first.stdout, repeated.stdout);
    let listed = invoke(&["jobs", "list", path]);
    assert!(listed.status.success());
    assert_eq!(
        String::from_utf8_lossy(&listed.stdout).trim(),
        format!("[{}]", String::from_utf8_lossy(&first.stdout).trim())
    );
    assert!(!invoke(&["jobs", "recover", path]).status.success());
    let recovered = invoke(&["jobs", "recover", path, "--offline"]);
    assert!(recovered.status.success());
    assert_eq!(
        String::from_utf8_lossy(&recovered.stdout).trim(),
        "{\"interrupted\":0}"
    );
}

#[test]
fn abandoned_diagnostic_requires_offline_recovery_and_never_reruns() {
    let directory = TestDirectory::new();
    let database = directory.0.join("node.db");
    let path = database.to_str().unwrap();
    let id = TaskId::new("abandoned").unwrap();
    let lease = DatabaseLease::acquire(&database).unwrap();
    {
        let mut store = SqliteTaskStore::open(&lease.database).unwrap();
        let queued = store.create(&id).unwrap();
        store
            .transition(&id, queued.version, TaskState::Running)
            .unwrap();
    }
    let busy = invoke(&["jobs", "recover", path, "--offline"]);
    assert_eq!(busy.status.code(), Some(1));
    assert!(busy.stdout.is_empty());
    assert!(String::from_utf8_lossy(&busy.stderr).contains("database is in use"));
    drop(lease);

    let retry = invoke(&["diagnostic", "run", path, id.as_str()]);
    assert_eq!(retry.status.code(), Some(1));
    assert!(retry.stdout.is_empty());
    assert!(String::from_utf8_lossy(&retry.stderr).contains("jobs recover <database> --offline"));
    let listed = invoke(&["jobs", "list", path]);
    assert!(listed.status.success());
    assert!(String::from_utf8_lossy(&listed.stdout).contains("\"state\":\"running\",\"version\":1"));

    let recovered = invoke(&["jobs", "recover", path, "--offline"]);
    assert!(recovered.status.success());
    assert_eq!(
        String::from_utf8_lossy(&recovered.stdout).trim(),
        "{\"interrupted\":1}"
    );
    let recovered_again = invoke(&["jobs", "recover", path, "--offline"]);
    assert!(recovered_again.status.success());
    assert_eq!(
        String::from_utf8_lossy(&recovered_again.stdout).trim(),
        "{\"interrupted\":0}"
    );
    let terminal = invoke(&["diagnostic", "run", path, id.as_str()]);
    assert!(terminal.status.success());
    assert!(String::from_utf8_lossy(&terminal.stdout)
        .contains("\"state\":\"interrupted\",\"version\":2"));

    let lease = DatabaseLease::acquire(&database).unwrap();
    let store = SqliteTaskStore::open(&lease.database).unwrap();
    let states: Vec<_> = store
        .events(&id)
        .unwrap()
        .iter()
        .map(|event| event.state)
        .collect();
    assert_eq!(
        states,
        [
            TaskState::Queued,
            TaskState::Running,
            TaskState::Interrupted
        ]
    );
}

#[test]
fn invalid_id_does_not_create_database_or_lock_file() {
    let directory = TestDirectory::new();
    let database = directory.0.join("node.db");
    assert!(
        !invoke(&["diagnostic", "run", database.to_str().unwrap(), "bad/id"])
            .status
            .success()
    );
    assert!(!database.exists());
    assert!(!directory.0.join("node.db.owner.lock").exists());
}

#[test]
fn status_retains_existing_machine_contract() {
    let status = invoke(&["status"]);
    assert!(status.status.success());
    assert_eq!(String::from_utf8_lossy(&status.stdout).trim(),
        "{\"schema_version\":1,\"network_enabled\":false,\"private_compute\":\"unavailable\",\"private_learning\":\"unavailable\"}");
}

#[test]
fn private_preflight_reports_the_same_unavailable_state_for_each_capability() {
    let v1_failure =
        b"{\"schema_version\":1,\"status\":\"unavailable\",\"error\":\"PRIVACY_PROFILE_UNAVAILABLE\"}";
    for operation in ["compute", "learning"] {
        let reply = invoke(&["privacy", "check", operation]);
        assert_eq!(reply.status.code(), Some(3));
        assert_eq!(
            String::from_utf8_lossy(&reply.stdout).trim(),
            String::from_utf8_lossy(v1_failure)
        );
        assert!(reply.stderr.is_empty());
    }
    let status = invoke(&["status"]);
    assert!(status.status.success());
    assert_eq!(
        String::from_utf8_lossy(&status.stdout).trim(),
        "{\"schema_version\":1,\"network_enabled\":false,\"private_compute\":\"unavailable\",\"private_learning\":\"unavailable\"}"
    );
}

#[test]
fn private_preflight_rejects_extra_arguments_or_unknown_operation_without_echo() {
    for case in [
        vec!["privacy", "check", "fixture-unknown"],
        vec!["privacy", "check", "compute", "fixture-unknown"],
        vec!["privacy", "check", "learning", "fixture-unknown"],
    ] {
        let reply = invoke(&case);
        assert_eq!(reply.status.code(), Some(2));
        assert!(reply.stdout.is_empty());
        assert!(!String::from_utf8_lossy(&reply.stderr).contains("fixture-unknown"));
    }
}
