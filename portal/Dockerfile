FROM node:20-alpine AS builder

WORKDIR /app/portal
COPY portal/package.json portal/package-lock.json* ./
RUN npm install

COPY portal/ ./
RUN npm run build

FROM node:20-alpine AS runner
WORKDIR /app/portal
ENV NODE_ENV=production

COPY --from=builder /app/portal/.next ./.next
COPY --from=builder /app/portal/public ./public
COPY --from=builder /app/portal/package.json ./package.json
COPY --from=builder /app/portal/node_modules ./node_modules

EXPOSE 3000
CMD ["npm", "run", "start"]
