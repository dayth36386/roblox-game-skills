import sys, os
import bpy, numpy as np
a=sys.argv[sys.argv.index('--')+1:]; out,cols,w=a[0],int(a[1]),int(a[2]); T=[]
for f in a[3:]:
    im=bpy.data.images.load(f); im.scale(w,int(w*im.size[1]/im.size[0])); x=np.empty(im.size[0]*im.size[1]*4,np.float32); im.pixels.foreach_get(x); T.append(x.reshape(im.size[1],im.size[0],4)[::-1])
h=max(t.shape[0] for t in T); rows=-(-len(T)//cols); O=np.ones((rows*h,cols*w,4),np.float32)
for i,t in enumerate(T): r,c=divmod(i,cols); O[r*h:r*h+t.shape[0],c*w:c*w+t.shape[1]]=t
im=bpy.data.images.new('o',O.shape[1],O.shape[0]); im.pixels.foreach_set(O[::-1].ravel()); im.filepath_raw=out; im.file_format='JPEG'; im.save()
