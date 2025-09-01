module.exports = {
  '*.{ts,tsx,js,jsx}': [
    'eslint --fix',
    'prettier --write',
  ],
  '*.{json,md,yml,yaml}': [
    'prettier --write',
  ],
  '*.py': [
    'black --line-length 100',
    'isort --profile black',
    'flake8 --max-line-length 100',
  ],
};