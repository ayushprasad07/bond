const { MongoClient, ObjectId } = require("mongodb");
let db;
const getDb = async () => db || (db = (await new MongoClient(process.env.MONGODB_URI).connect()).db("garden"));
const DEFAULTS = { heading: "Little Things, Big Dreams ✨", message: "Every little wish deserves a place among the stars. Write down the things you dream of, and let's make them happen." };
const text = (v, max) => String(v ?? "").trim().slice(0, max);
const clean = b => ({
  title: text(b.title, 120), description: text(b.description, 1000), category: text(b.category, 30),
  priority: ["low", "medium", "high"].includes(b.priority) ? b.priority : "medium",
  date: /^\d{4}-\d{2}-\d{2}$/.test(b.date) ? b.date : ""
});

module.exports = async (req, res) => {
  const send = (code, body) => res.status(code).json(body);
  res.setHeader("Cache-Control", "no-store");
  const { MONGODB_URI, WISH_PASSCODE, ADMIN_KEY } = process.env;
  if (!MONGODB_URI || !WISH_PASSCODE || !ADMIN_KEY) return send(500, { error: "Server is not configured." });
  const admin = req.headers["x-key"] === ADMIN_KEY;
  let key = "";
  try { key = decodeURIComponent(req.headers["x-key"] || ""); } catch {}
  if (!admin && key !== WISH_PASSCODE) return send(401, { error: "Wrong passcode." });
  try {
    const wishes = (await getDb()).collection("wishes"), settings = db.collection("settings");
    const body = req.body || {}, id = req.query.id;
    if (req.method === "GET") return send(200, {
      settings: { ...DEFAULTS, ...await settings.findOne({ _id: "page" }) },
      wishes: await wishes.find().sort({ createdAt: -1 }).limit(500).toArray()
    });
    if (req.method === "PUT") {
      if (!admin) return send(403, { error: "Admin only." });
      await settings.updateOne({ _id: "page" }, { $set: { heading: text(body.heading, 120), message: text(body.message, 400) } }, { upsert: true });
      return send(200, { ok: true });
    }
    if (req.method === "POST") {
      const wish = clean(body);
      if (!wish.title) return send(400, { error: "A title is required." });
      const now = new Date();
      await wishes.insertOne({ ...wish, status: "pending", createdAt: now, updatedAt: now, completedAt: null });
      return send(201, { ok: true });
    }
    if (!ObjectId.isValid(id)) return send(400, { error: "Invalid id." });
    const _id = new ObjectId(id);
    if (req.method === "DELETE") { await wishes.deleteOne({ _id }); return send(200, { ok: true }); }
    if (req.method === "PATCH") {
      let change;
      if (body.status) {
        if (!admin) return send(403, { error: "Admin only." });
        const done = body.status === "completed";
        change = { status: done ? "completed" : "pending", completedAt: done ? new Date() : null };
      } else {
        change = clean(body);
        if (!change.title) return send(400, { error: "A title is required." });
      }
      await wishes.updateOne({ _id }, { $set: { ...change, updatedAt: new Date() } });
      return send(200, { ok: true });
    }
    send(405, { error: "Method not allowed." });
  } catch (e) { console.error(e); send(500, { error: "The stars are unreachable. Try again." }); }
};
