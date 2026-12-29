#!/bin/bash
# Shared ssh helpers for the deploy scripts. Source this after SERVER_HOST, SERVER_USER, SSH and SCP
# are set, then call unlock_ssh_key and setup_ssh_mux. Together they mean a key with a passphrase is
# asked for once, and a single connection is reused for every ssh/scp step (so no password per step).
# Adapted from the AmigoPaws deploy scripts.

# ---- run commands when the script ends -------------------------------------------------------------
# on_exit CMD   Adds CMD to what runs on EXIT; newest first, and never replacing an earlier cleanup.
#               Use this instead of `trap ... EXIT` directly, or the ssh helpers below leak.
EXIT_CMDS=""
on_exit() {
  EXIT_CMDS="$1; $EXIT_CMDS"
  # shellcheck disable=SC2064
  trap "$EXIT_CMDS" EXIT
}

# ---- ssh: ask for the key passphrase once ----------------------------------------------------------
# Loads the key into an ssh-agent once (the one already running, or a temporary one that stops when
# the script ends). SSH_KEY, if set by the caller, names the key. A plain account-password login on
# Windows cannot be helped this way: set up a key for the server (ssh-copy-id).
unlock_ssh_key() {
  local state=0
  ssh-add -l >/dev/null 2>&1 || state=$?
  if [ "$state" -eq 2 ]; then   # no agent reachable
    eval "$(ssh-agent -s)" >/dev/null
    on_exit 'ssh-agent -k >/dev/null 2>&1'
    state=1
  fi
  if [ "$state" -eq 1 ]; then   # agent holds no keys yet
    echo "      Unlocking your ssh key once for this deploy..."
    if [ -n "${SSH_KEY:-}" ]; then ssh-add "$SSH_KEY"; else ssh-add; fi \
      || echo "      No key loaded into ssh-agent; ssh may ask for a password at each step."
  fi
  return 0
}

# ---- ssh: reuse one connection for every step ------------------------------------------------------
# macOS and Linux only; not Git Bash on Windows, where OpenSSH has no unix-socket multiplexing.
# SSH_MUX=0 forces it off, SSH_MUX=1 on.
SSH_MUX_DIR=""
setup_ssh_mux() {
  case "${SSH_MUX:-auto}" in 0|false|no|off) return 0 ;; esac
  if [ "${SSH_MUX:-auto}" = auto ]; then
    case "$(uname -s 2>/dev/null)" in MINGW*|MSYS*|CYGWIN*) return 0 ;; esac
  fi
  # A unix socket path is limited to about 100 characters, so keep it short (macOS's $TMPDIR is long).
  SSH_MUX_DIR="$(mktemp -d /tmp/ness-ssh.XXXXXX)" || { SSH_MUX_DIR=""; return 0; }
  local opts="-o ControlMaster=auto -o ControlPath=${SSH_MUX_DIR}/m -o ControlPersist=60"
  SSH="$SSH $opts"
  SCP="$SCP $opts"
  on_exit 'close_ssh_mux'
  echo "      ssh: reusing one connection for all steps."
}

close_ssh_mux() {
  [ -n "$SSH_MUX_DIR" ] || return 0
  # shellcheck disable=SC2086
  $SSH -O exit "${SERVER_USER}@${SERVER_HOST}" >/dev/null 2>&1 || true
  rm -rf "$SSH_MUX_DIR"
  SSH_MUX_DIR=""
}
