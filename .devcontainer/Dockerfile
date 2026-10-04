FROM mcr.microsoft.com/devcontainers/base:ubuntu-24.04

ARG PNGX_VERSION=0.11.1

# Create mount targets before Docker mounts the named volumes. Otherwise Docker
# can create their parent directories as root, preventing VS Code from starting.
RUN mkdir -p /home/vscode/.bash-history \
        /home/vscode/.vscode-server/data/User \
        /home/vscode/.vscode-server/data/agentSessionData \
        /home/vscode/.copilot/chats \
        /home/vscode/.copilot/session-state \
        /home/vscode/.config/gh \
        /home/vscode/.config/pngx \
        /home/vscode/.ssh \
    && chown -R vscode:vscode /home/vscode/.bash-history \
        /home/vscode/.vscode-server /home/vscode/.copilot \
        /home/vscode/.config /home/vscode/.ssh \
    && chmod 700 /home/vscode/.config/gh /home/vscode/.config/pngx /home/vscode/.ssh

RUN printf '\nshopt -s histappend\nPROMPT_COMMAND="history -a${PROMPT_COMMAND:+; $PROMPT_COMMAND}"\n' \
    >> /home/vscode/.bashrc

RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        git \
        jq \
        latexmk \
        make \
        poppler-utils \
        python3 \
        shellcheck \
        texlive-extra-utils \
        texlive-latex-base \
        texlive-latex-extra \
        texlive-luatex \
        texlive-xetex \
    && rm -rf /var/lib/apt/lists/*

RUN set -eux; \
    case "$(uname -m)" in \
      x86_64) asset="pngx-x86_64-unknown-linux-gnu.tar.gz" ;; \
      aarch64|arm64) asset="pngx-aarch64-unknown-linux-gnu.tar.gz" ;; \
      *) echo "unsupported architecture: $(uname -m)" >&2; exit 1 ;; \
    esac; \
    curl -fsSL "https://github.com/lukasmalkmus/pngx/releases/download/v${PNGX_VERSION}/${asset}" \
      | tar -xz -C /usr/local/bin; \
    chmod +x /usr/local/bin/pngx; \
    pngx version || true
