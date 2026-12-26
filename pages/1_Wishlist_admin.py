import json, urllib.request
import streamlit as st

st.title("Wishlist admin")
try:
    url, key = st.secrets["SITE_URL"].rstrip("/"), st.secrets["ADMIN_KEY"]
except (FileNotFoundError, KeyError):
    st.error("Add SITE_URL and ADMIN_KEY to .streamlit/secrets.toml."); st.stop()

def api(method="GET", body=None, wish=None):
    request = urllib.request.Request(
        f"{url}/api/wishes" + (f"?id={wish}" if wish else ""), method=method,
        data=json.dumps(body).encode() if body else None,
        headers={"x-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)

try:
    data = api()
except Exception as e:
    st.error(f"Could not reach the website. {e}"); st.stop()

with st.expander("Page text"):
    heading = st.text_input("Heading", data["settings"]["heading"])
    message = st.text_area("Message", data["settings"]["message"])
    if st.button("Save text"):
        api("PUT", {"heading": heading, "message": message}); st.rerun()

show = st.radio("Show", ["all", "pending", "completed"], horizontal=True)
st.button("Refresh")
for w in data["wishes"]:
    if show not in ("all", w["status"]):
        continue
    with st.container(border=True):
        st.text(f"{w['title']}  [{w['status']}]\n{w['description']}\nAdded {w['createdAt'][:10]}")
        a, b = st.columns(2)
        done = w["status"] == "completed"
        if a.button("Reopen" if done else "Mark completed", key="s" + w["_id"]):
            api("PATCH", {"status": "pending" if done else "completed"}, w["_id"]); st.rerun()
        if b.button("Delete", key="d" + w["_id"]):
            api("DELETE", wish=w["_id"]); st.rerun()
