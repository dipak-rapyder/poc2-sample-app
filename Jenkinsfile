// POC-2 CI pipeline: checkout -> build -> Trivy scan -> push to ECR -> update GitOps repo
// AWS access comes from the Jenkins EC2 IAM role (no AWS keys stored in Jenkins).
// GitHub access uses the Jenkins credential with ID "github-token".

pipeline {
    agent any

    // Check GitHub for new commits every ~2 minutes
    triggers {
        pollSCM('H/2 * * * *')
    }

    options {
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    environment {
        AWS_REGION   = 'ap-south-1'
        ECR_REGISTRY = '345063272236.dkr.ecr.ap-south-1.amazonaws.com'
        ECR_REPO     = 'poc2-sample-app'
        GITOPS_REPO  = 'github.com/dipak-rapyder/poc2-gitops.git'
        VALUES_FILE  = 'charts/sample-app/values.yaml'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    // Unique, traceable tag: <build number>-<short commit id>, e.g. 7-4529d70
                    env.GIT_SHORT = sh(script: 'git rev-parse --short HEAD', returnStdout: true).trim()
                    env.IMAGE_TAG = "${env.BUILD_NUMBER}-${env.GIT_SHORT}"
                    env.IMAGE     = "${env.ECR_REGISTRY}/${env.ECR_REPO}:${env.IMAGE_TAG}"
                }
                echo "Building image ${env.IMAGE}"
            }
        }

        stage('Build image') {
            steps {
                sh 'docker build -t "$IMAGE" .'
            }
        }

        stage('Trivy scan') {
            steps {
                // Security gate: fails the build on fixable HIGH/CRITICAL vulnerabilities
                sh '''
                    trivy image \
                      --severity HIGH,CRITICAL \
                      --ignore-unfixed \
                      --ignorefile .trivyignore \
                      --exit-code 1 \
                      --no-progress \
                      "$IMAGE"
                '''
            }
        }

        stage('Push to ECR') {
            steps {
                sh '''
                    aws ecr get-login-password --region "$AWS_REGION" \
                      | docker login --username AWS --password-stdin "$ECR_REGISTRY"
                    docker push "$IMAGE"
                '''
            }
        }

        stage('Update GitOps repo') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'github-token',
                                                  usernameVariable: 'GIT_USER',
                                                  passwordVariable: 'GIT_TOKEN')]) {
                    sh '''
                        rm -rf gitops
                        git clone "https://${GIT_USER}:${GIT_TOKEN}@${GITOPS_REPO}" gitops
                        cd gitops

                        # Point the Helm chart at the image we just built and scanned
                        sed -i -E "s|^(  tag: ).*|\\1\\"${IMAGE_TAG}\\"|" "$VALUES_FILE"
                        grep -n '  tag:' "$VALUES_FILE"

                        git config user.name  "jenkins-ci"
                        git config user.email "jenkins-ci@users.noreply.github.com"
                        git add "$VALUES_FILE"
                        git commit -m "ci: update sample-app image to ${IMAGE_TAG}"
                        git push origin HEAD:main
                    '''
                }
            }
        }
    }

    post {
        success {
            echo "Done: ${env.IMAGE} pushed and poc2-gitops updated. ArgoCD will deploy it."
        }
        failure {
            echo 'Pipeline failed. Check the stage marked red above.'
        }
        always {
            // Keep the Jenkins disk clean
            sh 'docker image rm "$IMAGE" || true'
            sh 'rm -rf gitops'
        }
    }
}
