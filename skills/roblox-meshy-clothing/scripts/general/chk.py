import sys,struct,subprocess,shutil
b=open(sys.argv[1],'rb').read();print(b[:8],len(b));p=32;blob=b''
def lz4(s,n):
    o=bytearray();i=0
    while i<len(s):
        t=s[i];i+=1;l=t>>4
        if l==15:
            while True:
                x=s[i];i+=1;l+=x
                if x!=255:break
        o+=s[i:i+l];i+=l
        if i>=len(s):break
        d=s[i]|s[i+1]<<8;i+=2;m=t&15
        if m==15:
            while True:
                x=s[i];i+=1;m+=x
                if x!=255:break
        for _ in range(m+4):o.append(o[-d])
    return bytes(o)
z=0;bad=0
while p<len(b):
    n=b[p:p+4];c,u,_=struct.unpack('<III',b[p+4:p+16]);p+=16;d=b[p:p+(c or u)];p+=c or u
    if c:
        if d[:4]==b'\x28\xb5\x2f\xfd':
            z+=1
            try:
                if shutil.which('zstd'):d=subprocess.run(['zstd','-dc'],input=d,capture_output=True).stdout
                else:
                    import compression.zstd as Z;d=Z.decompress(d)
            except Exception:bad+=1;d=b''
        else:d=lz4(d,u)
    blob+=d
    if n==b'END\0':print('END chunk ok');break
print('zstd chunks',z,'unread',bad)
for k in ['AnimeHair_ForUpload','TangJacket_ForUpload','QipaoCorset_ForUpload','PleatedSkirt_ForUpload','HeartBow_ForUpload','PlatformShoes_ForUpload','LeftShoeAccessory','TryOnMannequin','TryOnItems','TryOnRemote','105302894315081','116159299333602','103020968824766','PlatformShoe_Surface']:print(k,blob.count(k.encode()))
