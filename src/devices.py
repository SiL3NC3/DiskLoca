import subprocess,json

def devices():
    data=json.loads(subprocess.check_output(['lsblk','-J','-b','-o','NAME,PATH,TYPE,SIZE,MODEL,SERIAL,WWN,UUID,MOUNTPOINTS'],text=True))
    def mounts(node):
        return [p for p in node.get('mountpoints') or [] if p and p!='[SWAP]']+[p for c in node.get('children',[]) for p in mounts(c)]
    return [dict(d,roots=list(dict.fromkeys(mounts(d)))) for d in data['blockdevices'] if d['type']=='disk']
