# Deployment Guide – Image Hosting for Instagram API

The Instagram Graph API requires a **publicly accessible HTTPS URL** for each
image you want to post. Below are three options, from simplest to production-grade.

---

## Option A – ngrok (Local Dev / Testing)

1. Install ngrok: https://ngrok.com/download
2. Start your image server:
   ```bash
   python -c "
   from src.image_host import ImageServer
   s = ImageServer('generated_posts', port=8765)
   s.start()
   input('Press Enter to stop…')
   s.stop()
   "
   ```
3. In a second terminal, expose it:
   ```bash
   ngrok http 8765
   ```
4. Copy the `https://xxxx.ngrok-free.app` URL into `.env`:
   ```
   IMAGE_HOST_URL=https://xxxx.ngrok-free.app/generated_posts
   ```

---

## Option B – AWS S3 (Recommended for Production)

1. Create a public S3 bucket (or enable object-level ACLs).
2. Upload images after generation:
   ```bash
   aws s3 sync generated_posts/ s3://your-bucket/posts/ --acl public-read
   ```
3. Set in `.env`:
   ```
   IMAGE_HOST_URL=https://your-bucket.s3.ap-south-1.amazonaws.com/posts
   ```

---

## Option C – VPS / NGINX

If you deploy CyberPost on a VPS (DigitalOcean, AWS EC2, etc.):

```nginx
server {
    listen 443 ssl;
    server_name yourdomain.com;

    location /posts/ {
        alias /home/ubuntu/cyberpost/generated_posts/;
        autoindex off;
    }
}
```

Set in `.env`:
```
IMAGE_HOST_URL=https://yourdomain.com/posts
```

---

## Instagram Token Refresh

Long-lived tokens expire after **60 days**. Refresh them before they expire:

```bash
curl "https://graph.facebook.com/v19.0/oauth/access_token
  ?grant_type=fb_exchange_token
  &client_id=YOUR_APP_ID
  &client_secret=YOUR_APP_SECRET
  &fb_exchange_token=YOUR_SHORT_LIVED_TOKEN"
```

Store the returned token back in `.env` as `IG_ACCESS_TOKEN`.
