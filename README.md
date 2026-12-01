# Sandbox Chat: model + chat page + OpenShift Pipelines

git push -> clone -> build image -> deploy model and chat page

## 1. Push to a public GitHub repo (branch main)

    git init -b main
    git add .
    git commit -m "sandbox chat"
    git remote add origin https://github.com/<USER>/sandbox-chat.git
    git push -u origin main

## 2. Check the built-in task parameters

    for t in git-clone buildah; do echo "== $t"; oc get task $t -n openshift-pipelines -o jsonpath='{.spec.params[*].name}'; echo; done

The pipeline expects URL and REVISION (git-clone) and IMAGE (buildah).

## 3. Create the pipeline and run it

    oc apply -f tekton/pipeline.yaml
    sed "s|GIT_URL_PLACEHOLDER|https://github.com/<USER>/sandbox-chat.git|" tekton/run.yaml | oc create -f -
    tkn pipelinerun logs -f --last

## 4. Open the chat

    echo https://$(oc get route chat -o jsonpath='{.spec.host}')

The URL is public. Delete the route when you are done.

## 5. Run automatically on git push

    TOKEN=$(openssl rand -hex 20); echo $TOKEN
    oc create secret generic github-webhook --from-literal=token=$TOKEN
    oc apply -f tekton/triggers.yaml
    oc create route edge el-chat --service=el-chat --port=http-listener
    echo https://$(oc get route el-chat -o jsonpath='{.spec.host}')

GitHub repo -> Settings -> Webhooks -> Add webhook:
Payload URL = the address above, Content type = application/json,
Secret = the token, event = push.

## Troubleshooting

    oc get pods
    oc get events --sort-by=.lastTimestamp | tail -20
    oc describe quota

Old runs keep their volumes: tkn pipelinerun delete --keep 2

## Cleanup

    oc delete -f k8s/model.yaml
    oc delete deploy,svc,route chat
    oc delete -f tekton/triggers.yaml -f tekton/pipeline.yaml
    oc delete route el-chat; oc delete secret github-webhook
