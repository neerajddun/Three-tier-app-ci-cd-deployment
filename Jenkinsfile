pipeline {
    agent any

    environment {
        REGISTRY   = "neeraj91"
        IMAGE_TAG  = "v1.${BUILD_NUMBER}"
        GIT_REPO   = "https://github.com/neerajddun/Three-tier-app-ci-cd-deployment.git"
    }

    stages {

        stage('Checkout') {
            steps { checkout scm }
        }

        stage('Backend Unit Tests') {
            steps {
                // Runs pytest inside the Dockerfile "test" stage
                sh 'docker build --target test -t shop-backend-test backend/'
            }
        }

        stage('Build Images') {
            parallel {
                stage('Backend') {
                    steps { sh "docker build -t ${REGISTRY}/shop-backend:${IMAGE_TAG} backend/" }
                }
                stage('Frontend') {
                    steps { sh "docker build -t ${REGISTRY}/shop-frontend:${IMAGE_TAG} frontend/" }
                }
            }
        }

        stage('Trivy Scan') {
            steps {
                catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
                    sh "trivy image --exit-code 1 --severity CRITICAL --no-progress ${REGISTRY}/shop-backend:${IMAGE_TAG}"
                    sh "trivy image --exit-code 1 --severity CRITICAL --no-progress ${REGISTRY}/shop-frontend:${IMAGE_TAG}"
                }
            }
        }

        stage('Push Images') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds',
                        usernameVariable: 'DH_USER', passwordVariable: 'DH_PASS')]) {
                    sh '''
                        echo "$DH_PASS" | docker login -u "$DH_USER" --password-stdin
                        docker push $REGISTRY/shop-backend:$IMAGE_TAG
                        docker push $REGISTRY/shop-frontend:$IMAGE_TAG
                    '''
                }
            }
        }

        stage('Update GitOps Manifests') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'github-creds',
                        usernameVariable: 'GIT_USER', passwordVariable: 'GIT_TOKEN')]) {
                    sh '''
                        git config user.name "jenkins-ci"
                        git config user.email "jenkins@ci.local"
                        git fetch https://$GIT_USER:$GIT_TOKEN@$GIT_REPO master
                        git checkout -B master FETCH_HEAD

                        sed -i "s|image: .*shop-backend:.*|image: $REGISTRY/shop-backend:$IMAGE_TAG|"   k8s/backend/backend.yaml
                        sed -i "s|image: .*shop-frontend:.*|image: $REGISTRY/shop-frontend:$IMAGE_TAG|" k8s/frontend/frontend.yaml

                        git add k8s/backend/backend.yaml k8s/frontend/frontend.yaml
                        git commit -m "Update images to $IMAGE_TAG [skip ci]"
                        git push https://$GIT_USER:$GIT_TOKEN@$GIT_REPO master
                    '''
                }
            }
        }
    }

    post {
        always { cleanWs() }
    }
}
