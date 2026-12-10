pipeline {
    agent any

    triggers { pollSCM('H/2 * * * *') }

    options {
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    // Chosen at build time with "Build with Parameters".
    // Builds started by a Git change (pollSCM) use the default values.
    parameters {
        string(name: 'AWS_REGION', defaultValue: 'ap-south-1', description: 'AWS region of the ECR repository')
        string(name: 'ECR_REPO', defaultValue: 'poc2-sample-app', description: 'ECR repository name')
        string(name: 'CUSTOM_TAG', defaultValue: '', description: 'Optional image tag. Leave empty to use <build number>-<git commit>')
        choice(name: 'TRIVY_SEVERITY', choices: ['HIGH,CRITICAL', 'CRITICAL', 'MEDIUM,HIGH,CRITICAL'], description: 'Vulnerability severities that fail the build (first one is the default)')
        booleanParam(name: 'UPDATE_GITOPS', defaultValue: true, description: 'Write the new tag to the GitOps repo so ArgoCD deploys it')
        string(name: 'GITOPS_REPO', defaultValue: 'github.com/dipak-rapyder/poc2-gitops.git', description: 'GitOps repository, without https://')
        string(name: 'GITOPS_BRANCH', defaultValue: 'main', description: 'GitOps branch that ArgoCD watches')
        string(name: 'VALUES_FILE', defaultValue: 'charts/sample-app/values.yaml', description: 'Helm values file that holds image.tag')
    }

    // Copy the parameters into the environment so every sh step sees them, even on the first run
    environment {
        AWS_REGION     = "${params.AWS_REGION}"
        ECR_REPO       = "${params.ECR_REPO}"
        TRIVY_SEVERITY = "${params.TRIVY_SEVERITY}"
        GITOPS_REPO    = "${params.GITOPS_REPO}"
        GITOPS_BRANCH  = "${params.GITOPS_BRANCH}"
        VALUES_FILE    = "${params.VALUES_FILE}"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    // Dynamic values, worked out at run time instead of hardcoded
                    def account = sh(script: 'aws sts get-caller-identity --query Account --output text', returnStdout: true).trim()
                    env.ECR_REGISTRY = "${account}.dkr.ecr.${params.AWS_REGION}.amazonaws.com"
                    env.GIT_SHORT = sh(script: 'git rev-parse --short HEAD', returnStdout: true).trim()
                    env.IMAGE_TAG = params.CUSTOM_TAG?.trim() ? params.CUSTOM_TAG.trim() : "${env.BUILD_NUMBER}-${env.GIT_SHORT}"
                    env.IMAGE = "${env.ECR_REGISTRY}/${params.ECR_REPO}:${env.IMAGE_TAG}"
                    currentBuild.displayName = "#${env.BUILD_NUMBER} ${env.IMAGE_TAG}"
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
                sh 'trivy image --severity "$TRIVY_SEVERITY" --ignore-unfixed --ignorefile .trivyignore --exit-code 1 --no-progress "$IMAGE"'
            }
        }

        stage('Push to ECR') {
            steps {
                sh '''
                    aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$ECR_REGISTRY"
                    docker push "$IMAGE"
                '''
            }
        }

        stage('Update GitOps repo') {
            when { expression { return params.UPDATE_GITOPS } }
            steps {
                withCredentials([usernamePassword(credentialsId: 'github-token', usernameVariable: 'GIT_USER', passwordVariable: 'GIT_TOKEN')]) {
                    sh '''
                        rm -rf gitops
                        git clone --branch "$GITOPS_BRANCH" "https://${GIT_USER}:${GIT_TOKEN}@${GITOPS_REPO}" gitops
                        cd gitops
                        sed -i -E "s|^(  tag: ).*|\\1\\"${IMAGE_TAG}\\"|" "$VALUES_FILE"
                        grep -n '  tag:' "$VALUES_FILE"
                        git config user.name "jenkins-ci"
                        git config user.email "jenkins-ci@users.noreply.github.com"
                        git add "$VALUES_FILE"
                        git commit -m "ci: update sample-app image to ${IMAGE_TAG}"
                        git push origin HEAD:"$GITOPS_BRANCH"
                    '''
                }
            }
        }
    }

    post {
        success { echo "Done: ${env.IMAGE} pushed. GitOps update: ${params.UPDATE_GITOPS}" }
        failure { echo 'Pipeline failed. Check the stage marked red above.' }
        always {
            sh 'docker image rm "$IMAGE" || true'
            sh 'rm -rf gitops'
        }
    }
}