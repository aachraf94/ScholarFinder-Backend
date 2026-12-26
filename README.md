# ScholarFinder – Backend

![Django 5.0](https://img.shields.io/badge/Django%205.0-092E20?logo=django&logoColor=white)
![Elasticsearch](https://img.shields.io/badge/Elasticsearch-005571?logo=elasticsearch&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

## Project Overview
An intuitive web platform allowing users to browse and discover scientific articles with ease. Users can filter results, view article details, including full-text in text and PDF formats, and save their favorite articles. Administrators can manage moderators and initiate uploads of scientific articles from PDF files. Subsequently, moderators can verify and correct information extracted from the PDF articles.

## Features

- Search of scientific articles with Elasticsearch, and filters
- Import of PDF articles from Google Drive, with information extracted by GROBID
- Moderation: review and correction of the extracted information
- Favorite articles, and JWT authentication with user, moderator and administrator roles
- API documentation with Swagger

# Getting Started
## Prerequisites

* python
* pip
* mysql
* elasticsearch
  

## Installation
1-Clone the repository.

```bash
git clone https://github.com/aachraf94/ScholarFinder-Backend.git
cd ScholarFinder-Backend
```
2-Install dependencies.

```bash
python -m venv env
source env/bin/activate   # On Windows, use env\Scripts\activate
pip install -r requirements.txt
```

**Additionally**, you might need to configure your database settings in the `.env` file and perform migrations accordingly. The format for the `.env` file can be found in `./ScientificArticlesSearch/.env.example`.

**Create a New `.env` File:** Copy the contents of `./ScientificArticlesSearch/.env.example` and create a new file named `.env` in the same directory.


**Edit the `.env` File:** Open the newly created `.env` file and update the database-related configurations with your own settings. This may include settings such as `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, etc.

3-Start the development server.

```bash
cd ScientificArticlesSearch
python manage.py runserver
```

## Unit Tests
To ensure the robustness and correctness of the application, unit tests are included. Follow these steps to run the unit tests:
1. **Navigate to the Project Directory:**

   ```bash
   cd ScientificArticlesSearch
   ```
2. Run Unit Tests
   ```bash
   python manage.py test
   ```
   

## Docker support
  ### Prerequisites
    * Docker
    * Docker Compose
  ### Usage

#### run the Docker containers :

   ```bash
   docker compose up --build
   ```
#### stopping the containers :
```bash
docker compose down
```


## Contributing


1- Create a new branch for your feature or bug fix.

```bash
git checkout -b feature/my-feature
```
2- Make your changes and commit them with a clear message.

```bash
git commit -m "Add new feature"
```
3- Push your branch to the repository.

```bash
git push origin feature/my-feature
```
4- Create a pull request to the main branch of the repository.

-Remember to update the `requirements.txt` file with the necessary Django and other package versions used in your project.
    
  ```bash
  pip freeze > requirements.txt
  ```

## Authors

Team project of the software engineering course (IGL) at ESI Algiers:
[Khaled Benmachiche](https://github.com/khaledbenmachiche), [Araar-Taha](https://github.com/Araar-Taha), [Ahmed Amine Guerraiche](https://github.com/aminetech26) and [Achraf Abdelkebir](https://github.com/aachraf94)

## License

[MIT](LICENSE)
