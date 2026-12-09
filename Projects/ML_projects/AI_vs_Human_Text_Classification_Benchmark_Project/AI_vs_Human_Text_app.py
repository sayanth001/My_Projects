import io
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.naive_bayes import MultinomialNB
from sklearn.metrics import accuracy_score, classification_report, ConfusionMatrixDisplay

st.set_page_config(page_title='AI vs Human Text Detection', page_icon='🤖', layout='wide')

st.title('🤖 AI vs Human Text Detection')
st.caption('AI vs Human Text Classification Benchmark dataset · TF-IDF features · Logistic Regression, Linear SVM and Naive Bayes')


# =========================================================
# Notebook code (same as the notebook)
# =========================================================

# Streamlit runs this whole file again on every click,
# @st.cache_data keeps the csv in memory so it is read only one time
@st.cache_data(show_spinner='Loading data...')
def load_csv(path):
    return pd.read_csv(path)


df = load_csv(r'D:\DS\ML\ML_project\ML_Project_Dataset\AI_vs_Human_Text_Classification_Benchmark.csv')

df.drop(columns=['source','fold'], inplace=True)

# these 3 are saved now, they are shown later in the Model performance tab
shape = df.shape

# df.info() only prints text, so it is saved in a buffer
buffer = io.StringIO()
df.info(buf=buffer)

# value count of label
df1 = df['label'].value_counts()

extra = load_csv(r'D:\DS\ML\ML_project\ML_Project_Dataset\other_human_text.csv')
extra['label'] = 0
df = pd.concat([df, extra[['text','label']]], ignore_index=True)

x = df['text']
y = df['label']


# Training is slow, @st.cache_resource keeps the trained models in memory
# so they do not train again on every click
@st.cache_resource(show_spinner='Training the models... first run takes some time')
def train_models(x, y):
    # stratify=y keeps the same Human : AI ratio in train and test
    xtrain, xtest, ytrain, ytest = train_test_split(x, y, test_size=0.3, random_state=41, stratify=y)

    # ngram_range=(1,2) : uses single words AND two-word pairs (in conclusion)

    # min_df=2 : ignore words that come only 1 time

    # max_features=200000 : keep only the 200000 most common words or pairs

    # sublinear_tf=True : long essays will not dominate

    TFVec = TfidfVectorizer(ngram_range=(1,2), min_df=2, max_features=200000, sublinear_tf=True)

    Vec_xtrain = TFVec.fit_transform(xtrain)
    Vec_xtest = TFVec.transform(xtest)

    # try 3 simple models and compare the accuracy

    models = {
        'Naive Bayes': MultinomialNB(),
        'Logistic Regression': LogisticRegression(max_iter=1000),
        'Linear SVM': LinearSVC()
    }

    for name, model in models.items():
        model.fit(Vec_xtrain, ytrain)

    return xtrain, xtest, ytrain, ytest, TFVec, Vec_xtrain, Vec_xtest, models


xtrain, xtest, ytrain, ytest, TFVec, Vec_xtrain, Vec_xtest, models = train_models(x, y)

# Use Logistic Regression as the final model,,,it is accurate than NB and it also gives the percentage chance predictions ,,, Linear SVM can't do with percentage) 
LR = models['Logistic Regression']

predict = LR.predict(Vec_xtest)


# preprocessing of raw text and prediction with percentage

def check_text(text):
    vec = TFVec.transform([text])
    result = LR.predict(vec)[0]
    chance = LR.predict_proba(vec)[0]

    if result == 1:
        st.warning('Prediction : AI written')
    else:
        st.success('Prediction : Human written')

    col1, col2 = st.columns(2)
    col1.metric('Human chance', str(round(chance[0] * 100, 1)) + ' %')
    col2.metric('AI chance', str(round(chance[1] * 100, 1)) + ' %')


text1 = '''Climate change is one of the most significant challenges facing the modern world. Rising global temperatures have led to more frequent extreme weather events, including heatwaves, floods, and droughts. Scientists emphasize the importance of reducing greenhouse gas emissions and adopting sustainable practices to mitigate its effects. Governments, businesses, and individuals all play a crucial role in protecting the environment and ensuring a healthier planet for future generations.'''

text2 = '''The coffee shop that is on the main street is closing. I saw the sign in the window when I walked past this morning.'''


# =========================================================
# Page layout : 2 tabs
# =========================================================

tab1, tab2 = st.tabs([' Predict', ' Model performance'])


# ---------------------------------------------------------
# Tab 1 : Predict
# ---------------------------------------------------------
with tab1:
    st.subheader('Check a text')

    user_text = st.text_area('Paste the text here', height=200)

    if st.button('Analyze', type='primary'):
        if user_text.strip() == '':
            st.warning('Please paste some text first')
        else:
            check_text(user_text)

    # text1 and text2 from the notebook
    with st.expander('Examples from the notebook (text1 and text2)'):
        st.write(text1)
        check_text(text1)

        st.write(text2)
        check_text(text2)


# ---------------------------------------------------------
# Tab 2 : Model performance
# ---------------------------------------------------------
with tab2:
    st.subheader('Dataset')

    st.write(f'Rows, Columns : {shape}')
    st.dataframe(df.head(20))

    with st.expander('df.info()'):
        st.text(buffer.getvalue())

    st.subheader('Label count')

    col1, col2 = st.columns(2)

    with col1:
        st.write('Original data')
        st.write(df1)

        fig, ax = plt.subplots(figsize=(5, 3.5))
        ax.bar(df1.index, df1.values, color='gray')
        ax.set_xticks([0, 1])
        ax.set_xticklabels(['Human','AI'])
        ax.set_xlabel('Label Type')
        ax.set_ylabel('Count')
        st.pyplot(fig)
        plt.close(fig)

    with col2:
        st.write('After adding the extra human text')
        st.write(df['label'].value_counts())

    st.subheader('Model comparison')

    cols = st.columns(3)
    i = 0
    for name, model in models.items():
        pred = model.predict(Vec_xtest)
        cols[i].metric(name, str(round(accuracy_score(ytest, pred) * 100, 2)) + ' %')
        i = i + 1

    st.subheader('Final model - Logistic Regression')

    st.metric('Accuracy', str(round(accuracy_score(ytest, predict) * 100, 2)) + ' %')

    col1, col2 = st.columns(2)

    with col1:
        # classification report shows how well the model does on each class, Human and AI separately.
        st.text(classification_report(ytest, predict, target_names=['Human','AI']))

    with col2:
        # ConfusionMatrixDisplay ploting
        fig, ax = plt.subplots(figsize=(5, 4))
        ConfusionMatrixDisplay.from_predictions(ytest, predict, display_labels=['Human','AI'], cmap='Greys', ax=ax)
        ax.set_title('Confusion Matrix')
        st.pyplot(fig)
        plt.close(fig)

    st.subheader('Overfitting and data leakage check')

    col1, col2, col3 = st.columns(3)

    # 1. Overfitting check - train and test accuracy should be close
    col1.metric('Train accuracy', str(round(accuracy_score(ytrain, LR.predict(Vec_xtrain)) * 100, 2)) + ' %')
    col2.metric('Test accuracy', str(round(accuracy_score(ytest, LR.predict(Vec_xtest)) * 100, 2)) + ' %')

    # 2. Data leakage check - same text repeated can make the test accuracy look too high
    col3.metric('Duplicate texts', int(df['text'].duplicated().sum()))




# streamlit run AI_vs_Human_Text_app.py