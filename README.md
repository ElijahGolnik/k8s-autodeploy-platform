### k8s-autodeploy-platform
 
## 1. Advanced Core infrastructure
* [ ] Implement Automatic Python Tests into Kubernetes Workflow
* [ ] Improve Python Code Quality
* [ ] Improve myself at self-writing scripts

## 2. Networking and Services
* [x] Implement Traefik to handle load balancing throughout network
* [ ] Maintain a localized cloud infrastructure
* [ ] Validate that the AWS Emulator is able to interact with deployment

## 3. CI/CD Pipeline Implementation
* [x] Deploy a working pipeline that never resets the network path no matter if Docker and Kubernetes were closed
* [ ] Deploy a working pipeline to a cloud registry
* [ ] Introduce Prometheus and Grafana

## 4. Production Readiness
* [ ] Implementing Terraform
* [x] Create a Kubernetes Inspector that checks for errors before deployment
* [ ] Implement Go Kubernetes CLI

## 5. Advanced Automation
* [x] Use Python logic and scripts to automate the internal processes of the pipeline and its health
* [ ] Implementing Rollback and Code/Script Verification
* [ ] Implement Security to protect against basic attacks

## Application Changes:

#Version 0.51
* Implemented new python scripts designed to inspect the deployment and run tests to ensure no ApiExceptions come up and if there are any, it autofails.
* Implemented new workflow that forces Kubernetes to run the tests against itself to determine if everything is healthy upon a push to GitHub.
* These tests can run independently whether kubernetes is running or offline.


## Startup

#Run Docker/Kubernetes
 * Cluster restores itself from its previous backup, which happens every 36 hours.
 * Open VS Code with the correct repository applied.
 * Open up MongoDB Compass
 * Launch the initial pipeline starter command. - Docker Compose Up
 * Auto-connects the database to the cluster and Docker
 * Automatically runs health checks, pod checks, and backup logs to ensure that there are no issues between versions.
 * Check the Image retention to ensure shell scripts are automatically culling any previous bad versions

## Version Updates
* V0.01
* V0.5 Alpha
* V0.51 Alpha
  
## Fixes / Changes
