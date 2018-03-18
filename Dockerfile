FROM atlassian/default-image:2
ENV DEBIAN_FRONTEND noninteractive
RUN apt-get update \
   && apt-get -y upgrade \
   && apt-get -y install python-pip \
   && apt-get -y install exuberant-ctags \
   && apt-get -y install subversion \
   && apt-get -y install indent \
   && apt-get -y install cproto \
   && apt-get -y install flex \
   && apt-get -y install bison \
   && apt-get -y install swig \
   && apt-get -y install libreadline-dev \
   && apt-get -y install libncurses5-dev \
   && apt-get -y install libsqlite3-dev \
   && apt-get install -qy texlive texlive-lang-french texlive-latex-extra  \
   && wget https://scm.cri.ensmp.fr/svn/nlpmake/trunk/makes/setup_pips.sh \
   && chmod +x setup_pips.sh \
   && ./setup_pips.sh --light --dynamic /usr/share/MYPIPS  export \
   && . /usr/share/MYPIPS/pipsrc.sh \
   && apt-get clean \
   && rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*
