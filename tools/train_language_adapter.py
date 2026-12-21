"""Local trusted PEFT LoRA trainer. Never ingest scraped content or execute generated code."""
import sys,json,unicodedata,random,math
from pathlib import Path
from contextlib import redirect_stdout
DATA=Path(__file__).resolve().parents[1]/"nexora"/"language_data"
def norm(s):return " ".join(unicodedata.normalize("NFKC",s).casefold().split()).strip(" .!?。")
def main():
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from peft import LoraConfig,get_peft_model
    base=Path(sys.argv[1]);out=Path(sys.argv[2])
    if base.name not in ("qwen-0.5b","qwen-1.5b") or not (base/".integrity.json").is_file():raise RuntimeError("Unsupported model")
    if not torch.cuda.is_available() or torch.cuda.mem_get_info()[0]<5.5*1024**3:raise RuntimeError("CUDA GPU with at least 5.5 GiB free VRAM required")
    torch.manual_seed(42)
    tok=AutoTokenizer.from_pretrained(base,local_files_only=True,trust_remote_code=False)
    model=AutoModelForCausalLM.from_pretrained(base,local_files_only=True,trust_remote_code=False,use_safetensors=True,torch_dtype=torch.float16).to("cuda")
    model.eval()
    starter=json.loads((DATA/"starter.json").read_text(encoding="utf8"))
    tests=[[k,x["question"],x["answers"]] for k,x in starter.items()]+json.loads((DATA/"assessment.json").read_text(encoding="utf8"))
    examples=json.loads((DATA/"practice.json").read_text(encoding="utf8"))
    if len(tests)!=44 or len(examples)!=34 or {norm(x[1]) for x in examples}&{norm(x[1]) for x in tests}:raise RuntimeError("Invalid train/evaluation split")
    system={"role":"system","content":"Return only the answer requested, without explanation."}
    def prompt(q):return [system,{"role":"user","content":q}]
    def evaluate(m):
        m.eval();scores=[]
        with torch.inference_mode():
            for _,q,answers in tests:
                ids=tok(tok.apply_chat_template(prompt(q),tokenize=False,add_generation_prompt=True),return_tensors="pt",add_special_tokens=False).input_ids.to("cuda")
                output=m.generate(input_ids=ids,attention_mask=torch.ones_like(ids),max_new_tokens=32,do_sample=False,pad_token_id=tok.eos_token_id,use_cache=True)
                answer=tok.decode(output[0,ids.shape[-1]:],skip_special_tokens=True)
                scores.append(norm(answer) in {norm(a) for a in answers})
        return scores
    before=evaluate(model)
    if all(before):return {"before":before,"after":before}
    model=get_peft_model(model,LoraConfig(r=4,lora_alpha=8,lora_dropout=0.0,target_modules=["q_proj","v_proj"],task_type="CAUSAL_LM"))
    model.config.use_cache=False
    model.train()
    opt=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=1e-4)
    examples=examples[:];random.Random(42).shuffle(examples)
    for _ in range(2):
        for _,q,a in examples:
            messages=prompt(q)
            prefix=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
            full=tok.apply_chat_template(messages+[{"role":"assistant","content":a}],tokenize=False,add_generation_prompt=False)
            input_ids=tok(full,return_tensors="pt",add_special_tokens=False).input_ids
            prompt_ids=tok(prefix,return_tensors="pt",add_special_tokens=False).input_ids
            if input_ids.shape[-1]>192 or prompt_ids.shape[-1]>=input_ids.shape[-1] or not torch.equal(input_ids[:,:prompt_ids.shape[-1]],prompt_ids):raise RuntimeError("Invalid training sequence")
            labels=input_ids.clone();labels[:,:prompt_ids.shape[-1]]=-100
            input_ids=input_ids.to("cuda");labels=labels.to("cuda")
            opt.zero_grad(set_to_none=True)
            loss=model(input_ids=input_ids,attention_mask=torch.ones_like(input_ids),labels=labels).loss
            if not math.isfinite(loss.item()):raise RuntimeError("Nonfinite loss")
            loss.backward()
            torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad],1.0,error_if_nonfinite=True)
            opt.step()
    model.config.use_cache=True
    after=evaluate(model)
    if all(not b or a for b,a in zip(before,after)) and sum(after)>sum(before):
        model.save_pretrained(out,safe_serialization=True)
    return {"before":before,"after":after}
if __name__=="__main__":
    with redirect_stdout(sys.stderr):result=main()
    print(json.dumps(result))
