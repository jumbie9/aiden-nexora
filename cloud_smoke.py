"""Test a running Aiden deployment. No inference requests unless --chat is used."""
import argparse,getpass,os
import httpx

def main():
    p=argparse.ArgumentParser();p.add_argument("url");p.add_argument("--chat",action="store_true",help="Optional remote model request, may incur credits")
    args=p.parse_args()
    password=os.getenv("AETHER_TEST_PASSWORD") or getpass.getpass("Admin password: ")
    with httpx.Client(base_url=args.url.rstrip("/"),timeout=100,auth=("admin",password),headers={"X-Nexora-Request":"1"}) as c:
        r=c.get("/healthz");r.raise_for_status();h=r.json()
        print("Health:",h);assert h["version"]=="4.5"
        r=c.get("/api/status");r.raise_for_status();print("Deployment:",r.json()["deployment"])
        r=c.post("/api/chat",json={"question":"hello"});r.raise_for_status();print("Greeting:",r.json()["answer"])
        if args.chat:
            if input("Make one provider inference request? It may cost credits. [y/N] ").lower()!="y":return
            r=c.post("/api/chat",json={"question":"Explain why the sky is blue in two sentences."});r.raise_for_status();print("Model:",r.json()["answer"])
if __name__=="__main__":main()
