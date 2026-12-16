"""Illustrative expected-value analysis, not prediction."""
def compare(options):
    out=[]
    for o in options:
        p=o["probability"]
        if not 0<=p<=1: raise ValueError("Probability must be 0–1")
        out.append({**o,"expected":round(p*o["success"]+(1-p)*o["failure"],4),
                    "low_probability_expected":round(max(0,p-.1)*o["success"]+(1-max(0,p-.1))*o["failure"],4),
                    "high_probability_expected":round(min(1,p+.1)*o["success"]+(1-min(1,p+.1))*o["failure"],4)})
    return sorted(out,key=lambda x:x["expected"],reverse=True)
