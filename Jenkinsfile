pipeline {
    agent any

    environment {
        DOCKERHUB_USER = 'your-dockerhub-username'          // <-- change this
        IMAGE_NAME     = "${DOCKERHUB_USER}/student-management-system"
        IMAGE_TAG      = "${BUILD_NUMBER}"
        DOCKERHUB_CRED = credentials('dockerhub-creds')      // Jenkins credential ID
    }

    triggers {
        githubPush()   // build automatically when GitHub sends a push webhook
    }

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    python3 -m venv venv
                    . venv/bin/activate
                    pip install --upgrade pip
                    pip install -r requirements.txt
                '''
            }
        }

        stage('Run Tests') {
            steps {
                sh '''
                    . venv/bin/activate
                    python -m pytest -v
                '''
            }
        }

        stage('Build Docker Image') {
            steps {
                sh '''
                    docker build -t ${IMAGE_NAME}:${IMAGE_TAG} -t ${IMAGE_NAME}:latest .
                '''
            }
        }

        stage('Push Image to Docker Hub') {
            steps {
                sh '''
                    echo "$DOCKERHUB_CRED_PSW" | docker login -u "$DOCKERHUB_CRED_USR" --password-stdin
                    docker push ${IMAGE_NAME}:${IMAGE_TAG}
                    docker push ${IMAGE_NAME}:latest
                '''
            }
        }

        stage('Deploy to Kubernetes') {
            steps {
                sh '''
                    kubectl apply -f k8s/
                    kubectl set image deployment/student-management-system web=${IMAGE_NAME}:${IMAGE_TAG}
                    kubectl rollout status deployment/student-management-system --timeout=180s
                '''
            }
        }
    }

    post {
        always {
            sh 'docker logout || true'
        }
        success {
            echo "Deployed ${IMAGE_NAME}:${IMAGE_TAG} successfully."
        }
        failure {
            echo 'Pipeline failed. Check the stage logs above.'
        }
    }
}
