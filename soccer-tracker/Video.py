
import yt_dlp


def descargar_video(url):
    opciones = {
        'format': 'best[height<=720]',
        'download_sections': '*0:00-1:00',
        'outtmpl': 'partido1.mp4'
    }
    with yt_dlp.YoutubeDL(opciones) as ydl:
        ydl.download([url])


if __name__ == '__main__':
    descargar_video('https://www.youtube.com/watch?v=CWnlGBVaRpQ')
    