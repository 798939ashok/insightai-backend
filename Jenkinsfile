<<<<<<< HEAD:Jenkinsfile
pipeline{
=======
pipeline {
>>>>>>> 6d30c92 (updated):jenkinsfile
    agent any

    stages {
        stage('1.chekout code'){
            steps{
                git branch: 'main',url: 'https://github.com/798939ashok/insightai-backend.git'

            }
        }
        stage('2.image build'){
        steps{
            sh 'docker build -t insightaifrontend .'
        }
        }
        stage('3.image scanning'){
            steps{
                sh 'docker trivy image insightaifrontend'
            }
        }
        stage('4.container running'){
            steps{
                sh 'docker run -d -p 3000:80 --name insightaifrontend insightaifrontend'
            }
        }

    }
    post{
        success{
            echo 'build success'
        }
        failure{
            echo 'build failed'
        }
    

    }
}
