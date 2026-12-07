# Управляющий контейнер Ansible (практика 14).
# Ansible не устанавливается в Windows: он запускается во временном контейнере,
# которому передаётся сокет Docker хоста.
FROM python:3.12-slim
RUN pip install --no-cache-dir ansible-core==2.20.11 requests
RUN ansible-galaxy collection install community.docker
# Шум зависимости cryptography при импорте ansible, к развёртыванию отношения не имеет
ENV PYTHONWARNINGS="ignore:DSA is deprecated"
WORKDIR /work
