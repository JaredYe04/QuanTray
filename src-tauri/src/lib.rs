use std::io::{BufRead, BufReader};
use std::net::{TcpStream, ToSocketAddrs};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::thread;
use std::time::{Duration, Instant};

use serde::Serialize;
use tauri::{AppHandle, Manager, RunEvent, State};

const DEFAULT_HOST: &str = "127.0.0.1";
const DEFAULT_PORT: u16 = 8765;
const STARTUP_TIMEOUT: Duration = Duration::from_secs(30);

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct BackendStatus {
    pub running: bool,
    pub pid: Option<u32>,
    pub host: String,
    pub port: u16,
    pub python_path: String,
    pub backend_dir: String,
    pub data_dir: String,
    pub health_ok: bool,
    pub message: String,
}

pub struct BackendManager {
    child: Option<Child>,
    host: String,
    port: u16,
    python_path: PathBuf,
    backend_dir: PathBuf,
    data_dir: PathBuf,
}

impl BackendManager {
    fn new(
        host: String,
        port: u16,
        python_path: PathBuf,
        backend_dir: PathBuf,
        data_dir: PathBuf,
    ) -> Self {
        Self {
            child: None,
            host,
            port,
            python_path,
            backend_dir,
            data_dir,
        }
    }

    fn start(&mut self) -> Result<(), String> {
        if self.is_running() {
            return Ok(());
        }

        let mut command = Command::new(&self.python_path);
        command
            .arg("-m")
            .arg("quantray")
            .current_dir(&self.backend_dir)
            .env("QUANTRAY_API_HOST", &self.host)
            .env("QUANTRAY_API_PORT", self.port.to_string())
            .env("QUANTRAY_DATA_DIR", &self.data_dir)
            .stdout(Stdio::piped())
            .stderr(Stdio::piped());

        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            const CREATE_NO_WINDOW: u32 = 0x08000000;
            command.creation_flags(CREATE_NO_WINDOW);
        }

        let mut child = command
            .spawn()
            .map_err(|error| format!("Failed to spawn Python backend: {error}"))?;

        if let Some(stderr) = child.stderr.take() {
            thread::spawn(move || {
                let reader = BufReader::new(stderr);
                for line in reader.lines().map_while(Result::ok) {
                    eprintln!("[python-backend] {line}");
                }
            });
        }

        if let Some(stdout) = child.stdout.take() {
            thread::spawn(move || {
                let reader = BufReader::new(stdout);
                for line in reader.lines().map_while(Result::ok) {
                    println!("[python-backend] {line}");
                }
            });
        }

        self.wait_until_healthy(&mut child)?;
        self.child = Some(child);
        Ok(())
    }

    fn wait_until_healthy(&self, child: &mut Child) -> Result<(), String> {
        let deadline = Instant::now() + STARTUP_TIMEOUT;
        while Instant::now() < deadline {
            if let Ok(Some(_)) = child.try_wait() {
                return Err("Python backend exited before becoming healthy".to_string());
            }
            if probe_health(&self.host, self.port) {
                return Ok(());
            }
            thread::sleep(Duration::from_millis(250));
        }

        let _ = child.kill();
        let _ = child.wait();
        Err(format!(
            "Python backend did not become healthy on {}:{} within {}s",
            self.host,
            self.port,
            STARTUP_TIMEOUT.as_secs()
        ))
    }

    fn stop(&mut self) {
        if let Some(mut child) = self.child.take() {
            let _ = child.kill();
            let _ = child.wait();
        }
    }

    fn restart(&mut self) -> Result<(), String> {
        self.stop();
        self.start()
    }

    fn pid(&self) -> Option<u32> {
        self.child.as_ref().map(|child| child.id())
    }

    fn is_running(&mut self) -> bool {
        self.child
            .as_mut()
            .map(|child| child.try_wait().ok().flatten().is_none())
            .unwrap_or(false)
    }

    fn health_ok(&self) -> bool {
        probe_health(&self.host, self.port)
    }

    fn status(&mut self) -> BackendStatus {
        let running = self.is_running();
        BackendStatus {
            running,
            pid: if running { self.pid() } else { None },
            host: self.host.clone(),
            port: self.port,
            python_path: self.python_path.display().to_string(),
            backend_dir: self.backend_dir.display().to_string(),
            data_dir: self.data_dir.display().to_string(),
            health_ok: running && self.health_ok(),
            message: if running {
                "Backend process is running".to_string()
            } else {
                "Backend process is not running".to_string()
            },
        }
    }

}

impl Drop for BackendManager {
    fn drop(&mut self) {
        self.stop();
    }
}

struct BackendState(Mutex<BackendManager>);

fn resolve_backend_dir(app: &AppHandle) -> PathBuf {
    if let Ok(resource_dir) = app.path().resource_dir() {
        let bundled = resource_dir.join("python-backend");
        if bundled.join("quantray").is_dir() {
            return bundled;
        }

        if resource_dir.join("quantray").is_dir() {
            return resource_dir;
        }
    }

    if let Ok(cwd) = std::env::current_dir() {
        let from_cwd = cwd.join("python-backend");
        if from_cwd.join("quantray").is_dir() {
            return from_cwd;
        }

        if let Some(parent) = cwd.parent() {
            let from_parent = parent.join("python-backend");
            if from_parent.join("quantray").is_dir() {
                return from_parent;
            }
        }
    }

    PathBuf::from("../python-backend")
}

fn resolve_data_dir(app: &AppHandle) -> PathBuf {
    if let Ok(app_data) = app.path().app_data_dir() {
        return app_data.join("data").join("storage");
    }

    resolve_backend_dir(app)
        .parent()
        .map(|parent| parent.join("data").join("storage"))
        .unwrap_or_else(|| PathBuf::from("data/storage"))
}

fn resolve_python_executable(backend_dir: &Path) -> PathBuf {
    // Prefer .venv (dev) over embedded runtime (production bundle).
    let embedded_candidates = if cfg!(windows) {
        vec![
            backend_dir.join(".venv").join("Scripts").join("python.exe"),
            backend_dir.join("runtime").join("python.exe"),
        ]
    } else {
        vec![
            backend_dir.join(".venv").join("bin").join("python3"),
            backend_dir.join(".venv").join("bin").join("python"),
            backend_dir.join("runtime").join("bin").join("python3"),
            backend_dir.join("runtime").join("bin").join("python"),
        ]
    };

    for candidate in embedded_candidates {
        if candidate.is_file() {
            return candidate;
        }
    }

    let system_candidates = if cfg!(windows) {
        vec!["python", "python3", "py"]
    } else {
        vec!["python3", "python"]
    };

    for candidate in system_candidates {
        if let Ok(path) = which::which(candidate) {
            return path;
        }
    }

    if cfg!(windows) {
        PathBuf::from("python")
    } else {
        PathBuf::from("python3")
    }
}

fn ensure_dir(path: &Path) -> Result<(), String> {
    std::fs::create_dir_all(path).map_err(|error| {
        format!(
            "Failed to create data directory {}: {error}",
            path.display()
        )
    })
}

fn probe_health(host: &str, port: u16) -> bool {
    (host, port)
        .to_socket_addrs()
        .ok()
        .and_then(|mut addrs| {
            addrs.find_map(|addr| {
                TcpStream::connect_timeout(&addr, Duration::from_millis(500)).ok()
            })
        })
        .is_some()
}

fn build_backend_manager(app: &AppHandle) -> Result<BackendManager, String> {
    let backend_dir = resolve_backend_dir(app);
    let data_dir = resolve_data_dir(app);
    ensure_dir(&data_dir)?;

    let python_path = resolve_python_executable(&backend_dir);
    Ok(BackendManager::new(
        DEFAULT_HOST.to_string(),
        DEFAULT_PORT,
        python_path,
        backend_dir,
        data_dir,
    ))
}

#[tauri::command]
fn get_backend_status(state: State<'_, BackendState>) -> Result<BackendStatus, String> {
    let mut manager = state
        .0
        .lock()
        .map_err(|_| "Backend state lock poisoned".to_string())?;
    Ok(manager.status())
}

#[tauri::command]
fn restart_backend(state: State<'_, BackendState>) -> Result<BackendStatus, String> {
    let mut manager = state
        .0
        .lock()
        .map_err(|_| "Backend state lock poisoned".to_string())?;
    manager.restart()?;
    Ok(manager.status())
}

#[tauri::command]
fn greet(name: &str) -> String {
    format!("Hello, {}! You've been greeted from Rust!", name)
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .setup(|app| {
            let mut manager = build_backend_manager(app.handle())?;
            manager.start()?;
            app.manage(BackendState(Mutex::new(manager)));
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            greet,
            get_backend_status,
            restart_backend
        ])
        .build(tauri::generate_context!())
        .expect("error while building tauri application")
        .run(|app_handle, event| {
            if matches!(event, RunEvent::Exit) {
                if let Some(state) = app_handle.try_state::<BackendState>() {
                    if let Ok(mut manager) = state.0.lock() {
                        manager.stop();
                    }
                }
            }
        });
}
