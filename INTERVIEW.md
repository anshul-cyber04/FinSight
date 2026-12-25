# Interview practice — explain in your own words
## 1. Authentication and CRUD
1. Why is Django's UserCreationForm safer than storing raw passwords?
2. How does filtering by request.user prevent insecure direct object references?
3. Why use DecimalField rather than FloatField for money?
## 2. CSV import
1. How do validation and preview differ from committing rows?
2. What fields identify suspected duplicates, and when could this heuristic be wrong?
3. Why is the import performed inside transaction.atomic?
## 3. Categorization
1. What does TF-IDF represent, and what does Logistic Regression predict?
2. Why must merchant names not overlap between training and testing?
3. Why do perfect synthetic scores fail to establish real-world accuracy?
## 4. Dashboard
1. How are monthly totals computed without binary floating-point rounding?
2. Why are income and expense recorded separately rather than as signed strings?
3. How are expense-category percentages calculated and what happens with no expenses?
## 5. REST API
1. How do serializers validate incoming JSON?
2. How does the API prevent a user changing another user's transaction?
3. Why is CSRF protection still needed with session-authenticated writes?
## 6. Tests and CI
1. How does Django's test database protect local data?
2. What is a regression test for cross-user isolation?
3. How does GitHub Actions detect changes that break tests or migrations?
