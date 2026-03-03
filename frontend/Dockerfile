FROM node:20-slim

WORKDIR /app

COPY package*.json ./

RUN npm config set fetch-retry-maxtimeout 10000 && \
    npm config set fetch-retries 5 && \
    npm config set audit false && \
    npm config set fund false && \
    npm install --loglevel http

COPY . .

EXPOSE 3000

CMD ["npm", "run", "dev"]