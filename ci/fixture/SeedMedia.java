package com.sbgaleri.fixture;

import android.app.Instrumentation;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Bundle;
import android.provider.MediaStore;
import java.io.ByteArrayOutputStream;
import java.io.OutputStream;
import java.security.MessageDigest;

public class SeedMedia extends Instrumentation {
    @Override public void onCreate(Bundle arguments) { super.onCreate(arguments); start(); }
    @Override public void onStart() {
        Bundle result=new Bundle();
        try {
            Bitmap image=Bitmap.createBitmap(96,96,Bitmap.Config.ARGB_8888);
            for(int y=0;y<96;y++) for(int x=0;x<96;x++)
                image.setPixel(x,y,0xff000000|((x*2)&255)<<16|((y*2)&255)<<8|((x+y)&255));
            ByteArrayOutputStream bytes=new ByteArrayOutputStream();
            if(!image.compress(Bitmap.CompressFormat.PNG,100,bytes)) throw new IllegalStateException("PNG encode failed");
            image.recycle();
            byte[] data=bytes.toByteArray();
            ContentResolver resolver=getTargetContext().getContentResolver();
            Uri collection=MediaStore.Images.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY);
            for(String name:new String[]{"SBTEST_20170815_A.png","SBTEST_COPY.png"}) {
                ContentValues values=new ContentValues();
                values.put(MediaStore.Images.Media.DISPLAY_NAME,name);
                values.put(MediaStore.Images.Media.MIME_TYPE,"image/png");
                values.put(MediaStore.Images.Media.RELATIVE_PATH,"Pictures/SB-Smoke/");
                values.put(MediaStore.Images.Media.IS_PENDING,1);
                Uri uri=resolver.insert(collection,values);
                if(uri==null) throw new IllegalStateException("MediaStore insert failed");
                boolean published=false;
                try {
                    try(OutputStream stream=resolver.openOutputStream(uri,"w")){
                        if(stream==null)throw new IllegalStateException("No output stream");
                        stream.write(data);
                    }
                    ContentValues done=new ContentValues();
                    done.put(MediaStore.Images.Media.IS_PENDING,0);
                    if(resolver.update(uri,done,null,null)!=1)throw new IllegalStateException("Publish failed");
                    try(Cursor c=resolver.query(uri,new String[]{"_display_name","_size","is_pending"},null,null,null)){
                        if(c==null||!c.moveToFirst()||!name.equals(c.getString(0))||c.getLong(1)!=data.length||c.getInt(2)!=0)
                            throw new IllegalStateException("Fixture row verification failed: "+name);
                    }
                    published=true;
                } finally {if(!published)resolver.delete(uri,null,null);}
            }
            StringBuilder hash=new StringBuilder();
            for(byte b:MessageDigest.getInstance("SHA-256").digest(data)) hash.append(String.format(java.util.Locale.ROOT,"%02x",b&255));
            result.putString("fixture_sha256",hash.toString());
            result.putString("stream","Fixture publication verified");
            finish(-1,result);
        } catch(Throwable e){result.putString("stream",android.util.Log.getStackTraceString(e));finish(0,result);}
    }
}
