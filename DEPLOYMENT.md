# Deployment Guide

This project is prepared for a low-cost public deployment setup:

- Frontend: Vercel
- Backend: Render

## Recommended Architecture

- Deploy `vue_frontend` to Vercel
- Deploy `fastapi_backend` to Render
- Configure the frontend to call the Render backend URL
- Configure the backend CORS to allow the Vercel frontend domain

## 1. Deploy Frontend to Vercel

Official references:

- Vercel environment variables: https://vercel.com/docs/environment-variables
- Vercel project settings: https://vercel.com/docs/projects/project-configuration/project-settings

Steps:

1. Import this GitHub repository into Vercel.
2. Set the project Root Directory to `vue_frontend`.
3. Keep the default Vite build command `npm run build`.
4. Keep the output directory as `dist`.
5. Add these environment variables in Vercel Project Settings:

```env
VITE_API_BASE_URL=https://YOUR-RENDER-BACKEND.onrender.com
VITE_WS_BASE_URL=wss://YOUR-RENDER-BACKEND.onrender.com
```

6. Trigger a deployment.

## 2. Deploy Backend to Render

Official references:

- Render Docker deploys: https://render.com/docs/docker
- Render monorepo support: https://render.com/docs/monorepo-support
- Render blueprint spec: https://render.com/docs/blueprint-spec
- Render health checks: https://render.com/docs/health-checks

This repository already includes:

- `fastapi_backend/Dockerfile`
- `fastapi_backend/.dockerignore`
- `render.yaml`

Steps:

1. In Render, create a new Web Service from this GitHub repository.
2. Use the Blueprint flow or configure the service manually.
3. If configuring manually:
   - Runtime: Docker
   - Root Directory: `fastapi_backend`
   - Dockerfile Path: `./Dockerfile`
   - Health Check Path: `/health`
4. Add these environment variables in Render:

```env
LLM_API_KEY=your_llm_api_key_here
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_PRIMARY_MODEL=qwen-max-latest
LLM_FALLBACK_MODEL=qwen3-235b-a22b

ASR_PROVIDER=dashscope
ASR_API_KEY=your_asr_api_key_here
ASR_MODEL=paraformer-v1

OSS_ACCESS_KEY_ID=your_oss_access_key_id_here
OSS_ACCESS_KEY_SECRET=your_oss_access_key_secret_here
OSS_BUCKET=your_oss_bucket_here
OSS_ENDPOINT=oss-cn-beijing.aliyuncs.com

ALLOWED_ORIGINS=https://YOUR-VERCEL-DOMAIN.vercel.app
```

Notes:

- Render injects `PORT` automatically, and the backend is now configured to use it.
- Because this app needs `ffmpeg`, Docker deployment is the safer choice.

## 3. Connect Frontend and Backend

After Render gives you a public backend URL:

1. Go back to Vercel.
2. Update:

```env
VITE_API_BASE_URL=https://YOUR-RENDER-BACKEND.onrender.com
VITE_WS_BASE_URL=wss://YOUR-RENDER-BACKEND.onrender.com
```

3. Redeploy the Vercel project.
4. In Render, set:

```env
ALLOWED_ORIGINS=https://YOUR-VERCEL-DOMAIN.vercel.app
```

5. Redeploy the Render service if required.

## 4. Validation Checklist

- Frontend homepage opens on Vercel
- Backend `/health` returns `200`
- Browser can create a task successfully
- WebSocket progress updates arrive correctly
- Final transcript and summary are visible in the frontend

## 5. Current Limitations

- Render free instances may sleep when idle
- Task state is still stored in memory
- Results are not persisted across service restarts
- OSS and model credentials still need to be configured manually on the platforms
