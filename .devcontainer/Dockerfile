FROM ghcr.io/ansible/community-ansible-dev-tools:latest

RUN microdnf install -y git openssh-clients sudo vim && microdnf clean all

RUN useradd -m vscode && echo "vscode ALL=(ALL) NOPASSWD:ALL" >> /etc/sudoers

USER vscode
WORKDIR /workspace