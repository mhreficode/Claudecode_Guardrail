# Disposable playground image for the workshop.
# Minimal Node 20 base, runs as the built-in non-root `node` user, no extra
# packages. The project copy is mounted at runtime into /work; nothing
# sensitive is ever baked into the image.
FROM node:20-slim

USER node
WORKDIR /work

# Default command is harmless; the real task command is passed at `docker run`.
CMD ["node", "--version"]
