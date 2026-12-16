Create artifacts repository
gcloud artifacts repositories create ai-agent-repo   --repository-format=docker   --location=northamerica-northeast1   --description="Docker images for AI applications"
Create and push docker image
gcloud builds submit   --tag northamerica-northeast1-docker.pkg.dev/gcp-cohort-3/ai-agent-repo/ai-agent:v1   --project=gcp-cohort-3
Create the secret
gcloud secrets create gemini-api-key --replication-policy="automatic"
Add your Gemini API key
The easiest and safest approach is through the Google Cloud Console.
1.	Open Google Cloud Secret Manager.
2.	Select project gcp-cohort-3.
3.	Find and open gemini-api-key.
4.	Click Add new version.
5.	Paste your actual Gemini API key into the secret value field.
6.	Click Add new version to save.

gcloud secrets versions list gemini-api-key

Deploy
gcloud run deploy ai-agent   --image northamerica-northeast1-docker.pkg.dev/gcp-cohort-3/ai-agent-repo/ai-agent:v1   --region northamerica-northeast1   --set-secrets="GOOGLE_API_KEY=gemini-api-key:1"   --port=8080 --allow-unauthenticated
If 403 error then give below
gcloud run services update ai-agent   --region northamerica-northeast1   --project gcp-cohort-3   --no-invoker-iam-check



