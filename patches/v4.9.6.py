"""Reproducible v4.9.6 overlay for the verified v4.9.5 source ZIP."""
from pathlib import Path
import hashlib

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError(f"Expected exactly one occurrence: {old[:100]}")
    return text.replace(old, new)

p=Path('app/src/main/java/com/ntt/sparrow/sppeq/SparrowOtaProtocol.java')
s=p.read_text()
old='        require(id.matches("[0-9a-fA-F]{8}(?:-dirty)?[-:]best1306p_ibrt"),"Unsupported source firmware family: "+id);'
new='''        // PRO_0015 revision 1d15fbee can report only the short Git SHA in 0x8F.
        // It is a known project revision; an arbitrary bare SHA is not a family identifier.
        boolean familyTagged=id.matches("[0-9a-fA-F]{8}(?:-dirty)?[-:]best1306p_ibrt");
        boolean knownBareRevision=id.equalsIgnoreCase("1d15fbee");
        require(familyTagged||knownBareRevision,"Unsupported source firmware family: "+id);'''
p.write_text(replace_once(s,old,new))

p=Path('tools/OtaProtocolTest.java')
s=p.read_text()
old='    static final SparrowOtaProtocol.Listener NONE='
new='''    static byte[] sourceWithId(String id){
        byte[] prefix=Arrays.copyOf(source(),13), revision=id.getBytes(StandardCharsets.US_ASCII);
        byte[] p=Arrays.copyOf(prefix,prefix.length+revision.length+1);
        System.arraycopy(revision,0,p,prefix.length,revision.length);return p;
    }
    static final SparrowOtaProtocol.Listener NONE='''
s=replace_once(s,old,new)
old='        byte[] wrong=source();wrong[4]=1;'
new='''        check(SparrowOtaProtocol.sourceIdentity(sourceWithId("1d15fbee")).equals("1d15fbee"),"known bare PRO_0015 source");
        check(SparrowOtaProtocol.sourceIdentity(sourceWithId("1D15FBEE")).equals("1D15FBEE"),"known bare source uppercase");
        check(SparrowOtaProtocol.sourceIdentity(sourceWithId("fddd6560-best1306p_ibrt")).equals("fddd6560-best1306p_ibrt"),"existing family source");
        rejects(()->SparrowOtaProtocol.sourceIdentity(sourceWithId("12345678")),"unknown bare revision rejected");
        rejects(()->SparrowOtaProtocol.sourceIdentity(sourceWithId("1d15fbee-other")),"unrecognized suffix rejected");
        byte[] bare=sourceWithId("1d15fbee");
        rejects(()->SparrowOtaProtocol.sourceIdentity(Arrays.copyOf(bare,bare.length-1)),"unterminated bare revision rejected");
        byte[] wrongBare=sourceWithId("1d15fbee");wrongBare[4]=1;
        rejects(()->SparrowOtaProtocol.sourceIdentity(wrongBare),"known revision with wrong device type rejected");
        byte[] badMagic=sourceWithId("1d15fbee");badMagic[0]=0;
        rejects(()->SparrowOtaProtocol.sourceIdentity(badMagic),"known revision with wrong magic rejected");
        byte[] wrong=source();wrong[4]=1;'''
s=replace_once(s,old,new)
for old,new in [
    ('new String[]{"none","segment"','new String[]{"none","bareSource","unknownBareSource","segment"'),
    ('if(fault.equals("none")){check(!failed&&p.result.applyAccepted','if(fault.equals("none")||fault.equals("bareSource")){check(!failed&&p.result.applyAccepted'),
    ('else check(failed&&m.apply==0,"no Apply on "+fault);','''else check(failed&&m.apply==0,"no Apply on "+fault);
            if(fault.equals("unknownBareSource"))check(m.dataPackets==0&&!p.result.applySent,"unknown bare source blocks DATA and Apply");'''),
    ('int cmd,apply;byte[] payload;','int cmd,apply,dataPackets;byte[] payload;'),
    ('if(c==0x92)apply++;if(c==0x85&&','if(c==0x92)apply++;if(c==0x85)dataPackets++;if(c==0x85&&'),
    ('case 0x8e:byte[] s=source();','case 0x8e:byte[] s=fault.equals("bareSource")?sourceWithId("1d15fbee"):fault.equals("unknownBareSource")?sourceWithId("12345678"):source();'),
]:
    s=replace_once(s,old,new)
p.write_text(s)

for name in ['app/build.gradle','app/src/main/java/com/ntt/sparrow/sppeq/SparrowProductUi.java','app/src/main/java/com/ntt/sparrow/sppeq/MainActivity.java','app/src/main/res/values/strings.xml']:
    p=Path(name)
    s=replace_once(p.read_text(),'4.9.5','4.9.6')
    if name=='app/build.gradle':
        s=replace_once(s,'versionCode 495','versionCode 496')
    p.write_text(s)

# Require byte-identical results to the locally validated source files.
expected={
'app/build.gradle':'aeaf2e82bbaf15b006c9b0eea97f36180d937e57581d3f7f352b90180f301be8',
'app/src/main/java/com/ntt/sparrow/sppeq/MainActivity.java':'27f12e19e1711157c1c8ef5c1341dfdf07ad0f47f33a62209f1a486bbf7ee00d',
'app/src/main/java/com/ntt/sparrow/sppeq/SparrowOtaProtocol.java':'439abf1fbe01aee3a42b8afa3b12506cd136a54cbb78cb502d9cfde2672e0c98',
'app/src/main/java/com/ntt/sparrow/sppeq/SparrowProductUi.java':'0139d128edffa4383c2e6bd90a79840977d3fe6b99f8b549d6e72e0a2574cd71',
'app/src/main/res/values/strings.xml':'59a5dc78d6eeb61313872e847390eb22069b46be24c49c60b712fcac70a0542d',
'tools/OtaProtocolTest.java':'8d1cbdc75b2871bcc6f70aea09a192e8f1ca3d596da11514ccdde2a475a3dc3b',
}
for name,digest in expected.items():
    actual=hashlib.sha256(Path(name).read_bytes()).hexdigest()
    if actual!=digest:
        raise RuntimeError(f'Patched file digest mismatch: {name}: {actual}')
    print('PATCH SHA256 PASS',name,actual)
