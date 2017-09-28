# we would prefer a symbolic link, but it does not work on windows
import os
target = os.path.join(os.path.dirname(__file__),
                    '../../../opentuner_git/opentuner/utils/adddeps.py')

#                    '/g/g92/thiago/ICE/opentuner_git/opentuner/utils/adddeps.py')
#print "HUHUHU ",target
execfile(target, dict(__file__=target))
