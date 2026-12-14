# Student Management System: Automated CI/CD with Jenkins, Docker, Kubernetes and Ansible

Flask + SQLAlchemy + Flask-Login + Bootstrap 5 admin dashboard, delivered through a
GitHub → Jenkins → Docker Hub → Kubernetes pipeline.

Default login: **admin / Admin@123** (change it in `.env`).

## 1. Project structure
```
student-management-system/
├── app.py  config.py  requirements.txt  pytest.ini
├── Dockerfile  docker-compose.yml  Jenkinsfile
├── .env.example  .gitignore  .dockerignore
├── models/      admin.py  department.py  student.py
├── routes/      auth.py  dashboard.py  students.py  departments.py
├── templates/   base, login, dashboard, students, add/edit_student, departments, ...
├── static/      css/style.css  js/script.js
├── tests/       test_app.py
├── k8s/         secret.yaml  mysql.yaml  deployment.yaml  service.yaml
└── ansible/     inventory.ini  playbook.yml  ansible.cfg
```

## 2. Run locally

**Ubuntu**
```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-pip git
cd student-management-system
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # edit SECRET_KEY and ADMIN_PASSWORD
python app.py
```

**Windows (PowerShell)**: install Python 3.12 (tick "Add to PATH") and Git first.
```powershell
cd student-management-system
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python app.py
```
Open http://localhost:5000. SQLite is used when `DATABASE_URL` is empty.

Run the tests: `python -m pytest -v`

**With Docker Compose (MySQL):** `cp .env.example .env && docker compose up --build`

## 3. Push to GitHub
```bash
git init
git add .
git commit -m "Initial commit: Student Management System"
git branch -M main
git remote add origin https://github.com/<your-user>/student-management-system.git
git push -u origin main
```

## 4. Docker image: build and push
```bash
docker build -t <dockerhub-user>/student-management-system:v1 .
docker run -p 5000:5000 <dockerhub-user>/student-management-system:v1   # quick check
docker login
docker push <dockerhub-user>/student-management-system:v1
```

## 5. Ansible: prepare Jenkins and Kubernetes machines (Ubuntu 22.04/24.04)
```bash
sudo apt install -y ansible sshpass
cd ansible
# edit inventory.ini with your IPs, then:
ansible-playbook playbook.yml --syntax-check
ansible-playbook playbook.yml --limit jenkins_server --ask-become-pass
ansible-playbook playbook.yml --limit k8s_nodes --ask-become-pass
```
The Jenkins play installs Java 17, Jenkins, Docker, kubectl and gives the `jenkins` user Docker access.
The Kubernetes play prepares nodes (swap off, containerd, kubeadm, kubelet, kubectl).
After the node play, create the cluster with `sudo kubeadm init` (or use minikube/kind for a lab).

## 6. Kubernetes deployment (manual first run)
1. Edit `k8s/deployment.yaml`: set `image: <dockerhub-user>/student-management-system:latest`.
2. Change the passwords in `k8s/secret.yaml`.
```bash
kubectl apply -f k8s/
kubectl get pods
kubectl rollout status deployment/student-management-system
```
Open `http://<node-ip>:30080` (minikube: `minikube service student-management-system --url`).

Useful: `kubectl logs deploy/student-management-system`, `kubectl rollout undo deployment/student-management-system`.

## 7. Configure Jenkins
1. Open `http://<jenkins-ip>:8080`, unlock with `sudo cat /var/lib/jenkins/secrets/initialAdminPassword`, install suggested plugins.
2. **Manage Jenkins → Credentials → Global → Add Credentials**: kind *Username with password*, your Docker Hub user + access token, ID **`dockerhub-creds`**.
3. Copy the cluster kubeconfig to the Jenkins server:
   ```bash
   sudo cp ~/.kube/config /var/lib/jenkins/.kube/config
   sudo chown jenkins:jenkins /var/lib/jenkins/.kube/config
   sudo -u jenkins kubectl get nodes     # must work
   ```
4. Edit `DOCKERHUB_USER` in `Jenkinsfile` and push it.
5. **New Item → Pipeline** → *Pipeline script from SCM* → Git → your repo URL → branch `main` → script path `Jenkinsfile`.
6. Tick **GitHub hook trigger for GITScm polling**, save, click **Build Now** once.

## 8. Test automatic deployment after a GitHub commit
1. GitHub repo → **Settings → Webhooks → Add webhook**:
   Payload URL `http://<jenkins-public-ip>:8080/github-webhook/`, content type `application/json`, event *Just the push event*.
   (If Jenkins is on a private network, expose it with `ngrok http 8080` and use that URL, or switch the trigger to `pollSCM('* * * * *')`.)
2. Change something visible, e.g. the heading text in `templates/dashboard.html`.
3. `git add . && git commit -m "Update dashboard text" && git push`
4. Jenkins starts a build by itself: Checkout → Install → Tests → Docker build → Push → Deploy.
5. Verify: `kubectl get pods` (new pods rolling in), refresh the app in the browser and check the change.
6. Break a test on purpose to show that a failing build stops before deployment.
