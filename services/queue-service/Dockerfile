FROM node:22-alpine

WORKDIR /app
COPY services/queue-service/package.json services/queue-service/package-lock.json ./
RUN npm ci
COPY services/queue-service/tsconfig.json ./tsconfig.json
COPY services/queue-service/src ./src
RUN npm run build

ENV NODE_ENV=production
EXPOSE 8010
CMD ["node", "dist/main.js"]
