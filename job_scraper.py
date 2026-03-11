import requests
from bs4 import BeautifulSoup


def extract_job_description(url):

    try:
        response = requests.get(url)

        soup = BeautifulSoup(response.text, "html.parser")

        paragraphs = soup.find_all("p")

        job_text = ""

        for p in paragraphs:
            job_text += p.get_text() + " "

        return job_text[:3000]

    except:
        return ""