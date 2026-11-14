# .*pre-2(.+).{N}
from wrapper import *
# if pre-2 doesnot exist, use pre-1 
from escape_me import *

def glolbal_decision_6(string):
    if len(string)>4: #checking if string is gt4
        gt4 = True
        shorted_str = escape_me(string[:3])
        len_after_shorted = str(len(string[3:]))
        return shorted_str+".{"+len_after_shorted+"}"
    elif len(string)==0:
        return "" #if whatever is empty
    else:
        return escape_me(string)

def pattern_6_beta(grep,
        pyre,
        GreedyStatus,
        lhs,
        rhs,
        LINE_NUM,
        preb,
        postb,
        pre_spc,
        post_spc
):
    if GreedyStatus:
        quantifier = ".*?"
    else:
        quantifier = ".*"
    
    res = preb.split()
    if lhs==True and rhs==True:
        return "non_useful_pattern"

    # capture rule (see notes below): no RHS to stop at -> [^ ]+, otherwise .+
    capture = "[^ ]+" if rhs else ".+"

    if len(res)>=1:
        # a varying side is left out; the leading .* / trailing .* covers it
        pre_res = "" if lhs else escape_me(res[-1])
        if lhs:
            quantifier = ".*" # non-greedy with no anchor would swallow the whole line into the capture
        try:
            final_post = glolbal_decision_6(postb.split()[0])
        except IndexError:
            if pyre:
                res = f"re.findall(\"{quantifier}{pre_res}{pre_spc}([^ ]+)$\",TXT)"
                return res
            elif grep:
                res = f"{GREP_PRE}{pre_spc}[^ ]+${GREP_POST}"
                return res
            else:
                res = f"sed -E -n '{LINE_NUM}s/.*{pre_res}{pre_spc}([^ ]+)$/\\1/p'"
                return res
        if rhs:
            final_post = ""
        if pyre==True:
            res = f"re.findall(\"{quantifier}{pre_res}{pre_spc}({capture}){post_spc}{str(final_post)}.*\",TXT)"
            return res
        else:
            return f"sed -E -n '{LINE_NUM}s/.*{pre_res}{pre_spc}({capture}){post_spc}{str(final_post)}.*/\\1/p'"

    elif len(postb.split())==0: #if len is zero for postb
        if pyre==True:
            res =  f"re.findall(\"^([^ ]+){post_spc}$\",TXT)"
            return res
        elif pyre==False:
            return f"sed -E -n '{LINE_NUM}s/^([^ ]+){post_spc}$/\\1/p'"
    else:
        final_post = "" if rhs else glolbal_decision_6(postb.split()[0])

        if pyre==True:
            res = f"re.findall(\"^([^ ]+){post_spc}{str(final_post)}.*\",TXT)"
            return res
        elif pyre==False:
            return f"sed -E -n '{LINE_NUM}s/^([^ ]+){post_spc}{str(final_post)}.*/\\1/p'"


"""
if needed, get text after target and set it as boundary from Js instead of using \\s+ 
- When RHS-vary, we use [^ ]+ since, no RHS
- We can't use (.+) as it goes till EOL since no RHS
- When LHS-vary, we use (.+) since RHS is present, it won't go EOL
- If LHS-vary and RHS-vary, return "Not useful pattern" 

"""
