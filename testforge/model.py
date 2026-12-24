"""Optional local Hugging Face inference. Output is an advisory draft, never an executed test."""
import os
from functools import lru_cache
MODEL_ID='HuggingFaceTB/SmolLM2-135M-Instruct'
@lru_cache(maxsize=1)
def load_model():
    from transformers import AutoTokenizer, AutoModelForCausalLM
    path=os.environ.get('TESTFORGE_MODEL_PATH')
    if not path: raise RuntimeError('Add a local Hugging Face model directory in TESTFORGE_MODEL_PATH.')
    return AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False),AutoModelForCausalLM.from_pretrained(path,local_files_only=True,trust_remote_code=False)
def suggest(run):
    # Only check categories and status counts are passed to the model, not URLs, source or credentials.
    try:
        tokenizer,model=load_model()
        # Fixed names are authored by this tool; external paths, labels and source are excluded.
        names={'Mobile viewport':'mobile viewport is missing','Duplicate element IDs':'HTML element IDs are duplicated','Document title':'document title is missing','HTML language':'HTML language is missing','Image alt attributes':'image alternative text attributes are missing','Form field labeling':'some form field labels need review','Fragment anchors':'some fragment anchors need review','HTTP response status':'HTTP status is not successful','JSON response parses':'JSON response cannot be parsed'}
        signals=list(dict.fromkeys(names.get(c['name'],c['category']+' requires review') for c in run['checks'] if c['status'] in ('FAIL','ERROR','REVIEW')))[:4]
        prompt='You are a software tester. '+('The website or API has these check signals: '+ ' and '.join(signals)+'.' if signals else 'The existing automated checks passed; browser journeys are not yet validated.')+' In one short sentence, describe the first manual test you would perform. Answer:'
        inputs=tokenizer.apply_chat_template([{'role':'user','content':prompt}],tokenize=True,add_generation_prompt=True,return_tensors='pt',return_dict=True)
        out=model.generate(**inputs,max_new_tokens=64,do_sample=False,repetition_penalty=1.15,pad_token_id=tokenizer.eos_token_id)
        return {'mode':'local Hugging Face model','text':tokenizer.decode(out[0][inputs['input_ids'].shape[1]:],skip_special_tokens=True),'verified':False}
    except Exception as e:
        return {'mode':'deterministic fallback','text':'Review failed checks and reproduce them manually. Validate intended user journeys using controlled test data. Confirm expected statuses and missing accessible names before creating defects.','verified':False,'reason':str(e)[:180]}
