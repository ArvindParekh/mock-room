// Loaded before their server (node --import). Whatever port their code listens on, it listens on the room's port, on
// localhost only, so the room can reach it and nothing else on the network can.
import net from "node:net";

const PORT = Number(process.env.ROOM_PORT);
const listen = net.Server.prototype.listen;
net.Server.prototype.listen = function (...args) {
  const done = args.find((a) => typeof a === "function");
  return listen.call(this, PORT, "127.0.0.1", done);
};
