pipeline {
    agent any

    stages {
        stage('2.image build') {
            steps {
                sh 'docker build -t insightaibackend .'
            }
        }
        stage('3.image scanning') {
            steps {
                sh 'trivy image --severity HIGH,CRITICAL insightaibackend:latest || true'
            }
        }
        stage('4.container running') {
            steps {
                sh 'docker rm -f backend || true'
                sh 'docker run -d -p 5000:5000 --name backend insightaibackend:latest'
            }
        }
    }
    post {
        success {
            echo 'build success'
        }
        failure {
            echo 'build failed'
        }
    }
}
