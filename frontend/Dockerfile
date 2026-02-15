FROM node:18-alpine
WORKDIR /usr/src/app
COPY package.json yarn.lock* ./
RUN yarn install --frozen-lockfile || npm install
COPY . .
CMD ["yarn", "start"]
