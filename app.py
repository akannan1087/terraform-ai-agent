"""Face: Streamlit interface for local evidence and AI-assisted analysis."""
import streamlit as st
from terraform_tools import PROJECTS, run_check

st.set_page_config(page_title='CoachDevOps Terraform AI Agent',page_icon='🛡️',layout='wide')
st.title('CoachDevOps | Terraform AI Agent')
st.caption('AI Lab 04 · Read-only infrastructure code diagnostics')
st.warning('Training samples only. Do not deploy. AI mode sends selected diagnostic evidence to OpenAI.')
project = st.selectbox('Training project', PROJECTS)
questions = ['Perform a complete infrastructure code audit.','Is this Terraform code secure?', 'Why does this configuration fail validation?', 'Does this code meet our tagging policy?', 'Review code quality and formatting.']
question = st.selectbox('Investigation',questions)
custom = st.text_input('Or ask your own question (no secrets)',max_chars=500)
if st.button('Ask AI Agent',type='primary'):
    st.session_state.pop('result', None)
    try:
        from agent import ask
        with st.spinner('Collecting evidence and analyzing findings…'):
            report,evidence = ask(project,custom.strip() or question)
        st.session_state['result']=(project,report,evidence)
    except Exception as e:
        st.error(f'Investigation failed: {type(e).__name__}. Check setup and API configuration.')
if st.button('Run all checks without AI'):
    st.session_state.pop('result', None)
    try:
        with st.spinner('Running local diagnostics…'):
            evidence={k:run_check(project,k) for k in ('security','validation','compliance','lint','format')}
        st.session_state['result']=(project,'Local diagnostic evidence only; no AI analysis.',evidence)
    except Exception as e:
        st.error(f'Local diagnostics failed: {type(e).__name__}. Check the training project and tools.')
if 'result' in st.session_state:
    selected,report,evidence=st.session_state['result']
    if selected==project:
        st.subheader('Investigation report')
        st.markdown(str(report))
        st.subheader('Evidence and tool status')
        expected = ('security','validation','compliance','lint','format')
        missing = [name for name in expected if name not in evidence]
        if missing:
            st.info('Not run: ' + ', '.join(missing))
        if any(data.get('status') in ('error','unavailable') for data in evidence.values()):
            st.warning('Some diagnostics failed or are unavailable. Do not treat incomplete evidence as a pass.')
        for name,data in evidence.items():
            with st.expander(f"{name}: {data.get('status','unknown')}"):
                st.json(data)
        st.info('Review recommendations and make any changes manually. Re-run diagnostics to verify.')
